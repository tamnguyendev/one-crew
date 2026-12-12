"""sandbox_docker: the `docker` backend of `onecrew sandbox run` (contract SBXDOCKER). The lead session runs in a Docker container on a
server reached over ssh, behind the sandbox interface of part A (sandbox_run: available / open; launch / fetch / close; lines / write /
stop / wait).

Isolation (decision D2): images by ID only; every container runs with --cap-drop ALL, no-new-privileges, a non-root --user (the server
user's uid, refused when 0), memory and pids limits and the label onecrew.sbx=<run>; the lead's only network is an --internal network
whose one way out is the allow-list proxy container; no --privileged, no docker.sock, no published port. Nothing is written to the server
host's own files: the working folder goes as a tar on stdin (docker cp) into a docker volume labelled with the run, the readonly_files into
a second labelled volume mounted :ro outside /work. close() removes containers, networks and volumes listed by the run's label only, then
counts what is left: anything above 0 is an error.

The Claude key (decision D3) is read once from environ[TOKEN_VARIABLE] and removed from that mapping at once. It travels on the stdin of
exactly one runner call, the start of the lead (docker exec -i): its first stdin line, which the start script reads into a shell
variable, exports as CLAUDE_CODE_OAUTH_TOKEN of the claude process and unsets, then exec's claude. It never touches a file (no key file
on the server or in the container), and is never in an argv, a -e/--env, a file name, a log line or an error.
available() refuses, without calling the server, inside an AI session (AI_SESSION_MARKERS) and when the key is missing.
LUUKHOA: when TOKEN_VARIABLE is not set, the key comes from a key source (sandbox_key.KeySource: the key stored in Windows Credential
Manager, else asking the owner in their own window), taken in available() after the configuration is read; a lead result line with
api_error_status 401 or 403 marks such a key refused, so the next run asks for a new one.

Retries live here, not in the runner: a listed read-only command that fails is sent once more; a write command is never sent twice and
its failure raises SandboxDockerError.

Registration (decision D1): at the end of this module, sandbox_run is loaded BY NAME and `docker` registered; only a missing sandbox_run
itself is skipped (the base of this contract has no part A), any other import error propagates."""
import functools
import hashlib
import importlib
import io
import json
import logging
import os
import re
import secrets
import shlex
import subprocess
import tarfile
import threading
import time
from pathlib import Path, PurePosixPath

from . import sandbox_docker_assets as assets
from . import sandbox_key

TOKEN_VARIABLE = 'ONECREW_SBX_CLAUDE_TOKEN'
AI_SESSION_MARKERS = ('CLAUDECODE', 'CLAUDE_CODE_CHILD_SESSION', 'CLAUDE_CODE_ENTRYPOINT', 'ONECREW_ACTOR')
CONFIG_NAME = 'sandbox-docker.json'
CONFIG_KEYS = ('host', 'user', 'key_file', 'image_id', 'proxy_image_id', 'allow', 'min_free_gb', 'memory', 'pids')
LABEL = 'onecrew.sbx'
GIB = 1024 ** 3
LEAD_TOKEN_VARIABLE = 'CLAUDE_CODE_OAUTH_TOKEN'
WORK_MOUNT, RO_MOUNT = '/work', '/ro'
PROXY_URL = f'http://proxy:{assets.PROXY_PORT}'
PROXY_ENV = ('HTTPS_PROXY', 'HTTP_PROXY', 'https_proxy', 'http_proxy')
NO_PROXY = 'localhost,127.0.0.1,::1'

IMAGE_ID = re.compile(r'sha256:[0-9a-f]{64}')
HOST_NAME = re.compile(r'[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+')
USER_NAME = re.compile(r'[a-z_][a-z0-9_-]{0,31}')
MEMORY = re.compile(r'[1-9][0-9]*[kmg]')
RO_NAME = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*')
ENV_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
SERVER_HOME = re.compile(r'/[A-Za-z0-9_./-]*')
RO_REFERENCE = re.compile(r'\{ro:([^{}]*)\}')
WINDOWS_RESERVED = re.compile(r'(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?')

# the start script of the lead (docker exec -i ... sh -c SCRIPT lead <argv...>): the first stdin line (the key, never a file) becomes the
# claude process's variable, the shell's own copy is unset, and claude replaces the shell; the rest of stdin (nothing) goes to claude.
# sh's read takes stdin byte by byte up to the newline, so nothing after the key line is consumed.
START_SCRIPT = (f'IFS= read -r k || exit 97; [ -n "$k" ] || exit 97; {LEAD_TOKEN_VARIABLE}=$k; unset k; '
                f'export {LEAD_TOKEN_VARIABLE}; exec "$@"')
# read-only commands, by their first words; only these are ever sent a second time, and never with stdin data (so `docker cp` here is
# only the copy OUT of a container, `docker cp <container>:/work -`; the copy in always carries its tar as stdin data)
READ_ONLY = (('pwd',), ('id', '-u'), ('id', '-g'), ('df',), ('docker', 'image', 'inspect'), ('docker', 'ps'), ('docker', 'network', 'ls'),
             ('docker', 'volume', 'ls'), ('docker', 'logs'), ('docker', 'cp'))
# what a label listing may return before it is passed to a removal (a docker ID or one of this module's names, never an option)
LISTED = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}')
# never sent in a docker run / exec / create (a second guard behind the argv this module builds)
FORBIDDEN_RUN = re.compile(r'^(--privileged|-p|--publish|-P|--publish-all|--cap-add|--device|--pid|--ipc|--uts|--userns)(=|$)|docker\.sock'
                           r'|^--(network|net)=?(host|container:)|^(--security-opt|-v|--volume|--mount)=')
# the same guard for the two-word form `--flag value`: these flags may only take these values
FORBIDDEN_PAIR = {'--network': lambda v: v == 'host' or v.startswith('container:'), '--net': lambda v: v == 'host' or v.startswith('container:'),
                  '--security-opt': lambda v: v != 'no-new-privileges',
                  '-v': lambda v: v.startswith(('/', '.', '~')) or 'docker.sock' in v,        # named (labelled) volumes only, no host path
                  '--volume': lambda v: True, '--mount': lambda v: True}
LEAD_DNS = '127.0.0.1'      # the lead's embedded DNS forwards nowhere: names outside the sandbox resolve only through the proxy

log_default = logging.getLogger('onecrew.sandbox_docker')


class SandboxDockerError(Exception):
    """A server step of the docker backend failed (the text never holds the key)."""


def scrubbed(method):
    """Every SandboxDockerError that leaves a public method passes its backend's scrub(): the key, held or already sent, is never in
    an error's text, whichever line built it."""
    @functools.wraps(method)
    def wrapper(self, *args, **kw):
        try:
            return method(self, *args, **kw)
        except SandboxDockerError as error:
            backend = getattr(self, 'backend', None) or getattr(getattr(self, 'session', None), 'backend', None) or self
            error.args = tuple(backend.scrub(a) if isinstance(a, str) else a for a in error.args)
            raise
    return wrapper


def read_only(argv, data=None):
    """True when argv is on the read-only list (and carries no stdin data): the only commands sent a second time after a failure."""
    if data is not None: return False
    words = tuple(str(w) for w in argv)
    return any(words[:len(p)] == p for p in READ_ONLY)


class SshRunner:
    """The ssh layer (from the THUSBX runner): every server command is one ssh call, quoted with shlex; BatchMode, IdentitiesOnly, never a
    password. A call without data gets stdin DEVNULL (ssh never reads the console). No retry here: the backend decides."""

    def __init__(self, host, user, key_file, run=subprocess.run, popen=subprocess.Popen):
        # key_file is the ssh identity file (ssh reads it), never the Claude key; every login word is checked by DockerBackend.guard_call
        self.login = ['ssh', '-i', str(key_file), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
                      '-o', 'ServerAliveInterval=30', f'{user}@{host}']
        self._run, self._popen = run, popen

    def line(self, argv):
        return ' '.join(shlex.quote(str(w)) for w in argv)

    def call(self, argv, data=None, timeout=None):
        """(exit, stdout bytes, stderr bytes); exit 124 when the timeout ran out."""
        stdin = {'stdin': subprocess.DEVNULL} if data is None else {'input': data}
        try:
            done = self._run(self.login + [self.line(argv)], capture_output=True, timeout=timeout, **stdin)
        except subprocess.TimeoutExpired:
            return 124, b'', f'timed out after {timeout} s'.encode()
        return done.returncode, done.stdout, done.stderr

    def start(self, argv, data=None):
        """A running command: .stdout (bytes lines), .wait(timeout), .kill(). data (if any) is written to stdin, which is then closed."""
        proc = self._popen(self.login + [self.line(argv)], stdin=subprocess.DEVNULL if data is None else subprocess.PIPE,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if data is not None:
            try:
                proc.stdin.write(data)
                proc.stdin.close()
            except OSError:
                pass
        return proc


class _Key:
    """Holds the key text; its repr never shows it."""
    __slots__ = ('_text',)

    def __init__(self, text): self._text = text
    def __repr__(self): return '<key hidden>'
    __str__ = __repr__
    def text(self): return self._text


class DockerBackend:
    """The `docker` sandbox backend. config: a dict of CONFIG_KEYS, or None to read <LOCALAPPDATA>/OneCrew/CONFIG_NAME; runner: the ssh
    layer (call / start), default SshRunner from the configuration; environ: the mapping the key is taken from (None = os.environ);
    log: a callable taking one line of text (default: the module's logger); keys: where a missing key is taken from (LUUKHOA,
    sandbox_key.KeySource; default: the Credential Manager store for the real environment, none when an environ is given)."""

    def __init__(self, config=None, runner=None, environ=None, log=None, keys=None):
        self.environ = os.environ if environ is None else environ
        self._key = _Key(self.environ.pop(TOKEN_VARIABLE)) if TOKEN_VARIABLE in self.environ else None   # read once, removed at once
        self._keys = keys if keys is not None else (sandbox_key.KeySource() if environ is None else None)
        self._key_source = 'variable' if self._key is not None else None
        self._marked = False
        if self.environ is not os.environ and TOKEN_VARIABLE in os.environ:
            os.environ.pop(TOKEN_VARIABLE)      # given a copy: the process's own environment must not keep it for the ssh children either
        self._given_config = config
        self._runner = runner
        self._log = log if log is not None else log_default.info
        self._facts = None
        self._spent = None      # after the key was sent: (its length, its sha256), so scrub still finds it; never the text itself

    def take_key(self):
        """The key text for the ONE runner call that sends it: from here on the backend holds no key (a later launch or open refuses),
        only its length and sha256 so that scrub() still hides it in any text."""
        text = self._key.text()
        self._key = None
        self._spent = (len(text), hashlib.sha256(text.encode('utf-8')).digest())
        return text

    # ---- configuration -------------------------------------------------------------------------------------------------------------
    def config_path(self):
        base = self.environ.get('LOCALAPPDATA')
        return Path(base) / 'OneCrew' / CONFIG_NAME if base else None

    def load_config(self):
        """(configuration dict, None) or (None, reason)."""
        if self._given_config is not None:
            config = self._given_config
        else:
            path = self.config_path()
            if path is None: return None, 'no configuration: LOCALAPPDATA is not set'
            if self.holds_key(str(path)): return None, 'the configuration path holds the Claude key: refused, not read'
            try:
                config = json.loads(path.read_text(encoding='utf-8'))
            except FileNotFoundError:
                return None, f'no configuration file {path}'
            except (OSError, ValueError) as error:
                return None, f'configuration file {path} unreadable: {type(error).__name__}'
        return config_problem(config)

    @property
    def config(self):
        return self.load_config()[0]

    def runner(self, config):
        if self._runner is None: self._runner = SshRunner(config['host'], config['user'], config['key_file'])
        return self._runner

    # ---- server calls --------------------------------------------------------------------------------------------------------------
    # ---- the key guard: one place that knows the key, while held (its text) and after it was sent (its length and sha256) ----------------
    def _spans(self, text):
        """(start, end) of every place the key appears in text."""
        text = str(text)
        if self._key is not None and self._key.text():
            key, found, i = self._key.text(), [], text.find(self._key.text())
            while i >= 0:
                found.append((i, i + len(key)))
                i = text.find(key, i + len(key))
            return found
        if self._spent:
            size, digest = self._spent
            found, i = [], 0
            while i + size <= len(text):
                if hashlib.sha256(text[i:i + size].encode('utf-8')).digest() == digest:
                    found.append((i, i + size))
                    i += size
                else:
                    i += 1
            return found
        return []

    def holds_key(self, *texts):
        """True when any of the texts (or of the words of a list or tuple among them) holds the key."""
        for text in texts:
            for word in (text if isinstance(text, (list, tuple)) else [text]):
                if self._spans(word): return True
        return False

    def guard(self, what, *texts):
        """Refuse (SandboxDockerError naming only `what`, never the text) when a word that would reach a process, a file name, a log
        line or an error holds the key."""
        if self.holds_key(*texts): raise SandboxDockerError(f'{what} holds the Claude key: refused, nothing sent')

    def key_refused(self, status):
        """LUUKHOA (D4): the lead's result says Anthropic refused the key (401/403). A key from the key source's store (or just stored) is
        marked refused once, so the next run asks for a new one; a key from TOKEN_VARIABLE or used once is never marked. True when marked."""
        if self._marked or self._keys is None or self._key_source not in ('store', 'asked'): return False
        self._marked = True
        try:
            marked = self._keys.mark_refused()
        except sandbox_key.Refused as error:
            self.say(f'the Claude key was refused (HTTP {status}) but the mark could not be written: {error}')
            return False
        self.say(f'the Claude key was refused (HTTP {status}): '
                 + ('the next run asks for a new one' if marked else 'the stored key has changed since, not marked'))
        return bool(marked)

    def scrub(self, text):
        text = str(text)
        parts, begin = [], 0
        for start, end in self._spans(text):
            parts += [text[begin:start], '<key>']
            begin = end
        return ''.join(parts) + text[begin:]

    def say(self, text):
        self._log(self.scrub(text))

    def guard_call(self, runner, argv):
        """The central check before EVERY runner call (call, write, start): the server argv and the local ssh words (-i key_file,
        user@host, every -o option) must not hold the key; the key goes only as stdin data, of the one start that carries it."""
        login = list(map(str, getattr(runner, 'login', []) or []))
        self.guard('a server command', list(map(str, argv)), ' '.join(map(str, argv)))     # each word, and the line ssh sends
        self.guard('the ssh login (key_file, user, host or an option)', login, ' '.join(login))

    def start(self, runner, argv, data):
        """Start a long-running server command (the lead), guarded like every call."""
        self.guard_call(runner, argv)
        return runner.start(list(argv), data=data)

    def call(self, runner, argv, data=None, timeout=600):
        """One server command; a read-only one (read_only) that fails is sent once more. Returns (exit, stdout bytes, stderr text);
        an exception of the runner on a write command becomes SandboxDockerError (exit -1 for a read-only one)."""
        self.guard_call(runner, argv)
        if data is not None: self.guard('stdin data of a server command', data.decode('utf-8', 'replace'))    # only the lead's start carries it
        tries = 2 if read_only(argv, data) else 1
        line = ' '.join(shlex.quote(str(w)) for w in argv)
        for attempt in range(1, tries + 1):
            try:
                code, out, err = runner.call(list(argv), data=data, timeout=timeout)
            except Exception as error:      # the runner's own failure (ssh not started, ...): never its text, which could echo stdin
                code, out, err = -1, b'', type(error).__name__.encode()
            err = self.scrub((err or b'').decode('utf-8', 'replace').strip())[-400:]
            self.say(f'$ {line[:1000]}' + (' (stdin data)' if data is not None else '') + f'  -> exit {code}'
                     + (f' (try {attempt} of {tries})' if tries > 1 else '') + (f': {err[-200:]}' if code != 0 and err else ''))
            if code == 0 or attempt == tries: return code, out or b'', err
        return code, out or b'', err

    def write(self, runner, argv, data=None, timeout=600):
        """A command that changes the server: sent once; a failure raises SandboxDockerError (never retried)."""
        code, out, err = self.call(runner, argv, data, timeout)
        if code != 0:
            raise SandboxDockerError(self.scrub(f'server command failed (exit {code}, not retried): {" ".join(map(str, argv[:4]))}: {err[-200:]}'))
        return out

    # ---- the interface ---------------------------------------------------------------------------------------------------------------
    def available(self):
        """None when the backend can open a sandbox, else the reason (text, never holding the key). Never raises."""
        try:
            reason = self._available()
        except SandboxDockerError as error:
            reason = str(error)
        return self.scrub(reason) if reason else None

    def _available(self):
        marker = next((name for name in AI_SESSION_MARKERS if name in self.environ), None)
        if marker:
            return ('running inside an AI session: the key is typed only in your own PowerShell window '
                    f'(this process has {marker} set)')
        config, reason = self.load_config()
        if reason: return reason
        if self._key is None and self._spent is None and self._keys is not None:     # LUUKHOA (D2): the store, else asking the owner
            try:
                text, self._key_source = self._keys.obtain(self.environ)
            except sandbox_key.Refused as error:
                return f'no Claude key: {error}'
            self._key = _Key(text)
            self.say(f'the Claude key comes from: {self._key_source}')
        # every configured value reaches an argv (ssh -i, user@host, docker run, the proxy's allow list) or a file name: none may hold the key
        held = [name for name in CONFIG_KEYS if self.holds_key([str(v) for v in config[name]] if isinstance(config[name], list) else str(config[name]))]
        if held: return f'the configuration value(s) {", ".join(held)} hold the Claude key: refused, nothing sent'
        if self._spent is not None:
            return (f'the Claude key of this backend was already sent to a lead (it is used once): set {TOKEN_VARIABLE} again in your '
                    'own PowerShell window and start a new run')
        if self._key is None or not self._key.text():
            return f'no Claude key: set {TOKEN_VARIABLE} in your own PowerShell window for this run'
        runner = self.runner(config)
        code, out, err = self.call(runner, ['pwd'], timeout=60)
        if code == 255: return f'ssh cannot reach {config["user"]}@{config["host"]} (exit 255): {err[-160:]}'
        home = out.decode('utf-8', 'replace').strip()
        if code != 0 or not SERVER_HOME.fullmatch(home) or '..' in home.split('/'):
            return f'the server did not give a usable home folder (exit {code}): {err[-160:]}'
        ids = []
        for flag in ('-u', '-g'):
            code, out, err = self.call(runner, ['id', flag], timeout=60)
            if code != 0 or not out.strip().isdigit(): return f'the server did not give the user id (id {flag}, exit {code})'
            ids.append(int(out.strip()))
        if ids[0] == 0: return 'the server user is root (uid 0): the sandbox runs only as a non-root user of the docker group'
        if ids[1] == 0: return 'the server user\'s group is root (gid 0): the sandbox runs only with a non-root group'
        for key in ('image_id', 'proxy_image_id'):
            code, out, err = self.call(runner, ['docker', 'image', 'inspect', '--format', '{{.Id}}', config[key]], timeout=60)
            found = out.decode('utf-8', 'replace').strip()
            if code == 255: return f'ssh cannot reach {config["user"]}@{config["host"]} (exit 255)'
            if code != 0 or found != config[key]:
                return f'{key} {config[key]} is not on the server (exit {code}, found {found[:80] or "nothing"}): build it with the image script'
        code, out, err = self.call(runner, ['df', '-B1', '--output=avail', home], timeout=60)
        numbers = [w for w in out.decode('utf-8', 'replace').split() if w.isdigit()]
        if code != 0 or not numbers: return f'free space on the server unreadable (df exit {code})'
        free = int(numbers[-1])
        if free < float(config['min_free_gb']) * GIB:
            return f'the server has {free / GIB:.1f} GiB free under {home}, below the floor of {config["min_free_gb"]} GiB'
        self._facts = {'config': config, 'runner': runner, 'home': home, 'uid': ids[0], 'gid': ids[1]}
        return None

    @scrubbed
    def open(self, workdir, readonly_files):
        """A new sandbox holding a copy of workdir; readonly_files {name: local file} are mounted read-only outside /work."""
        reason = self.available()       # the image IDs and the floor are checked before every open
        if reason: raise SandboxDockerError('sandbox unavailable: ' + reason)
        names = dict(readonly_files or {})
        self.guard('a readonly file name', [str(n) for n in names])         # each becomes a file name on the server and a lead argv word
        self.guard('a readonly file path', [str(p) for p in names.values()])
        self.guard('the working folder path', str(workdir))
        bad = [n for n in names if not RO_NAME.fullmatch(str(n))]
        if bad: raise self.error(f'readonly file names must match {RO_NAME.pattern}: {bad[:3]}')
        session = DockerSession(self, self._facts, Path(workdir), {str(n): Path(p) for n, p in names.items()})
        try:
            session.start()
        except BaseException as error:
            try:
                session.close()
            except SandboxDockerError as left:
                self.say(f'cleanup after a failed open of {session.run} (label {session.label}): {left}')
                if isinstance(error, SandboxDockerError): error.session = session     # the caller can still close() it
            raise
        return session

    def error(self, text):
        """A SandboxDockerError whose text never holds the key."""
        return SandboxDockerError(self.scrub(text))


def refused_status(line):
    """LUUKHOA (D4): 401 or 403 when the line is the lead's result record with that api_error_status, else None. Never raises (a line
    nested too deep is no result)."""
    if not line.startswith('{') or 'api_error_status' not in line: return None
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(record, dict) or record.get('type') != 'result': return None
    status = record.get('api_error_status')
    return status if status in (401, 403) and not isinstance(status, bool) else None


def config_problem(config):
    """(config, None) when the configuration is complete and well formed, else (None, reason)."""
    if not isinstance(config, dict): return None, 'the configuration is not a JSON object'
    missing = [k for k in CONFIG_KEYS if k not in config]
    if missing: return None, 'the configuration lacks ' + ', '.join(missing)
    problems = []
    if not isinstance(config['host'], str) or not config['host'] or re.search(r'[\s@]', config['host']) or config['host'].startswith('-'):
        problems.append('host')
    if not isinstance(config['user'], str) or not USER_NAME.fullmatch(config['user']): problems.append('user')
    if not isinstance(config['key_file'], str) or not config['key_file'] or config['key_file'].startswith('-'): problems.append('key_file')
    for key in ('image_id', 'proxy_image_id'):
        if not isinstance(config[key], str) or not IMAGE_ID.fullmatch(config[key]): problems.append(f'{key} (sha256:<64 hex>)')
    allow = config['allow']
    if not isinstance(allow, list) or not allow or not all(isinstance(h, str) and HOST_NAME.fullmatch(h) for h in allow):
        problems.append('allow (exact lowercase host names)')
    if isinstance(config['min_free_gb'], bool) or not isinstance(config['min_free_gb'], (int, float)) or config['min_free_gb'] < 0:
        problems.append('min_free_gb')
    if not isinstance(config['memory'], str) or not MEMORY.fullmatch(config['memory']) or memory_bytes(config['memory']) < 64 * 1024 ** 2:
        problems.append('memory (like 8g, at least 64m)')
    if isinstance(config['pids'], bool) or not isinstance(config['pids'], int) or config['pids'] < 16: problems.append('pids')
    if problems: return None, 'the configuration has wrong values: ' + ', '.join(problems)
    return config, None


def memory_bytes(text):
    return int(text[:-1]) * 1024 ** ' kmg'.index(text[-1])


def check_run(argv, target, scrub=str):
    """Refuse a docker run/exec argv whose docker options (the words before `target`, the image or the container) would weaken the
    isolation: a guard behind the argv built below; the command run inside the container is not docker's and is not checked."""
    words = list(map(str, argv))
    options = words[:words.index(target)]
    bad = [w for w in options if FORBIDDEN_RUN.search(w)]
    bad += [f'{flag} {value}' for flag, value in zip(options, options[1:]) if flag in FORBIDDEN_PAIR and FORBIDDEN_PAIR[flag](value)]
    if bad: raise SandboxDockerError(scrub(f'refused docker arguments: {bad[:3]}'))
    return argv


def tree_files(root):
    """(path, archive name) of every folder and regular file under root, never through a link or a junction, never outside root."""
    real_root = os.path.realpath(root)
    found = []

    def walk(folder, prefix):
        with os.scandir(folder) as entries:
            for entry in sorted(entries, key=lambda e: e.name):
                path = Path(entry.path)
                if entry.is_symlink() or getattr(path, 'is_junction', lambda: False)(): continue
                real = os.path.realpath(entry.path)
                if os.path.commonpath([real_root, real]) != real_root: continue
                name = prefix + entry.name
                if entry.is_dir(follow_symlinks=False):
                    found.append((path, name))
                    walk(entry.path, name + '/')
                elif entry.is_file(follow_symlinks=False):
                    found.append((path, name))
    walk(root, '')
    return found


class DockerSession:
    """One sandbox. Everything it puts on the server is a docker object labelled onecrew.sbx=<run>: the networks onecrew-sbx-<run>-in /
    -out, the volumes -work / -ro, the containers -files (created, never started: it holds both volumes for docker cp in and out), -proxy
    and -lead. No file or folder of the server host is written, so close() removes by the label only."""

    def __init__(self, backend, facts, workdir, readonly_files):
        self.backend, self.facts = backend, facts
        self.config, self.runner = facts['config'], facts['runner']
        self.run = time.strftime('%Y%m%d-%H%M%S') + '-' + secrets.token_hex(3)
        self.label = f'{LABEL}={self.run}'
        self.prefix = f'onecrew-sbx-{self.run}'
        self.workdir, self.readonly_files = workdir, readonly_files
        self.network_in, self.network_out = self.prefix + '-in', self.prefix + '-out'
        self.volume_work, self.volume_ro = self.prefix + '-work', self.prefix + '-ro'
        self.files, self.proxy, self.lead = self.prefix + '-files', self.prefix + '-proxy', self.prefix + '-lead'
        self.user = f'{facts["uid"]}:{facts["gid"]}'
        self.closed = False
        self.leads = []

    def ro_path(self, name):
        return f'{RO_MOUNT}/{name}'

    def tar_of(self, entries, writable):
        """A tar for `docker cp -a - <container>:<folder>`: a "." entry for the folder itself, then (path, name) entries, all owned by the
        server user (uid:gid), so the non-root lead can write /work; the read-only files are 0444 in 0555 folders (and mounted :ro).
        docker skips the "." entry: the folder's own owner comes from the lead image's /work (assets.WORK_LAYER), checked by start()."""
        uid, gid = self.facts['uid'], self.facts['gid']
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w', format=tarfile.PAX_FORMAT) as tar:
            def put(info, source=None):
                info.uid, info.gid, info.uname, info.gname = uid, gid, '', ''
                if info.isdir(): info.mode = 0o755 if writable else 0o555
                else: info.mode = (0o755 if info.mode & 0o111 else 0o644) if writable else 0o444
                tar.addfile(info, source)
            top = tarfile.TarInfo('.')
            top.type = tarfile.DIRTYPE
            put(top)
            for path, name in entries:
                self.backend.guard('a local file name or path', str(path), name)       # each name becomes a file name on the server
                info = tar.gettarinfo(str(path), arcname=name)
                if info.isdir(): put(info)
                elif info.isfile():
                    with open(path, 'rb') as source: put(info, source)
        return buf.getvalue()

    def upload(self):
        """(tar of the working folder, tar of the read-only files) for the two docker cp calls of start()."""
        for name, path in sorted(self.readonly_files.items()):
            if not path.is_file(): raise self.backend.error(f'readonly file {name} is not a file: {path}')
        failed = None
        try:
            return (self.tar_of(tree_files(self.workdir), writable=True),
                    self.tar_of(sorted((path, name) for name, path in self.readonly_files.items()), writable=False))
        except OSError as error:        # its text names a local path: only the type leaves, raised outside the except
            failed = type(error).__name__
        raise self.backend.error(f'reading the local files failed: {failed}')

    def start(self):
        b, run = self.backend, self.runner
        work, ro = self.upload()
        for volume in (self.volume_work, self.volume_ro):
            b.write(run, ['docker', 'volume', 'create', '--label', self.label, volume])
        b.write(run, check_run(['docker', 'create', '--name', self.files, '--label', self.label, '--network', 'none', '--read-only',
                                '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', self.user,
                                '--memory', '64m', '--memory-swap', '64m', '--pids-limit', '16',
                                '-v', f'{self.volume_work}:{WORK_MOUNT}', '-v', f'{self.volume_ro}:{RO_MOUNT}',
                                self.config['image_id'], 'true'], self.config['image_id']))
        b.write(run, ['docker', 'cp', '-a', '-', f'{self.files}:{WORK_MOUNT}'], data=work)
        b.write(run, ['docker', 'cp', '-a', '-', f'{self.files}:{RO_MOUNT}'], data=ro)
        b.write(run, ['docker', 'network', 'create', '--internal', '--label', self.label,
                      '-o', 'com.docker.network.bridge.inhibit_ipv4=true', self.network_in])
        b.write(run, ['docker', 'network', 'create', '--label', self.label, self.network_out])
        b.write(run, check_run(['docker', 'run', '-d', '--name', self.proxy, '--label', self.label, '--network', self.network_in,
                                '--network-alias', 'proxy', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
                                '--user', self.user, '--memory', '256m', '--memory-swap', '256m', '--pids-limit', '128',
                                self.config['proxy_image_id'], 'python3', '-u', assets.PROXY_PATH, str(assets.PROXY_PORT),
                                *self.config['allow']], self.config['proxy_image_id']))
        b.write(run, ['docker', 'network', 'connect', self.network_out, self.proxy])
        self.wait_proxy()
        env = [y for v in PROXY_ENV for y in ('-e', f'{v}={PROXY_URL}')] + ['-e', f'NO_PROXY={NO_PROXY}', '-e', f'no_proxy={NO_PROXY}',
                                                                             '-e', f'HOME={assets.LEAD_USER_HOME}']
        b.write(run, check_run(['docker', 'run', '-d', '--init', '--name', self.lead, '--label', self.label, '--network', self.network_in,
                                '--dns', LEAD_DNS,
                                '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', self.user,
                                '--memory', self.config['memory'], '--memory-swap', self.config['memory'],
                                '--pids-limit', str(self.config['pids']), '--tmpfs', '/tmp:rw,exec,nosuid,size=4g', *env,
                                '-v', f'{self.volume_work}:{WORK_MOUNT}', '-v', f'{self.volume_ro}:{RO_MOUNT}:ro', '-w', WORK_MOUNT,
                                self.config['image_id'], 'sleep', 'infinity'], self.config['image_id']))
        # the -work volume root takes its owner from the lead image's /work (copy-up at the -files create): a lead that cannot write
        # there (an image built before that folder was made, or by other ids) is refused here, before any key leaves this machine.
        # The probe is not a docker run and creates no object, so no label applies; docker exec runs as the container's run --user
        # (the non-root build UID:GID), so the probe is non-root.
        code, _, _ = b.call(run, ['docker', 'exec', self.lead, 'test', '-w', WORK_MOUNT], timeout=60)
        if code != 0:
            raise b.error(f'the lead ({self.user}) cannot write {WORK_MOUNT} (exit {code}): rebuild the lead image with this build script')

    def wait_proxy(self, tries=40, pause=0.5):
        for _ in range(tries):
            code, out, err = self.backend.call(self.runner, ['docker', 'logs', self.proxy], timeout=60)
            if code == 0 and any(line.startswith(assets.PROXY_READY) for line in out.decode('utf-8', 'replace').splitlines()): return
            time.sleep(pause)
        raise SandboxDockerError(f'the proxy {self.proxy} did not say {assets.PROXY_READY}')

    @scrubbed
    def launch(self, argv, env, limit_s):
        """Start the lead in the container: the key goes as the first stdin line of this one call (the start), never into a file."""
        b = self.backend
        if self.closed: raise b.error('the sandbox is closed')
        if self.leads: raise b.error('one lead per sandbox: stop() ends the whole lead container')
        key = b._key.text() if b._key is not None else ''
        if not key:
            raise b.error(f'the Claude key ({TOKEN_VARIABLE}) was already sent by this backend: it is used once' if b._spent is not None
                          else f'no Claude key ({TOKEN_VARIABLE})')
        if any(c.isspace() or c == '\0' for c in key): raise b.error(f'the Claude key ({TOKEN_VARIABLE}) must be one word (no spaces)')
        b.guard('the lead argv', [str(w) for w in argv])        # before any message names a word
        words = []
        for word in map(str, argv):
            unknown = [n for n in RO_REFERENCE.findall(word) if n not in self.readonly_files]
            if unknown: raise b.error(f'argv names readonly files that were not given: {unknown[:3]}')
            words.append(RO_REFERENCE.sub(lambda m: self.ro_path(m.group(1)), word))
        b.guard('the lead argv', words)
        pairs = []
        for name, value in (env or {}).items():
            if name in AI_SESSION_MARKERS or name in (TOKEN_VARIABLE, LEAD_TOKEN_VARIABLE):     # dropped whole: never reaches argv
                b.say(f'lead variable {name} left out'); continue
            # the name and the value both go into argv (-e NAME=VALUE): either one holding the key is refused, and the message names neither
            b.guard('a lead variable (its name or value)', str(name), str(value))
            if not ENV_NAME.fullmatch(str(name)): raise b.error(f'lead variable name refused: {name!r}')
            pairs += ['-e', f'{name}={value}']
        # every check before the key leaves this process; the key then travels only as stdin of this one start, so nothing is left to remove
        command = check_run(['docker', 'exec', '-i', '-w', WORK_MOUNT, *pairs, self.lead, 'sh', '-c', START_SCRIPT, 'lead', *words],
                            self.lead, b.scrub)
        b.guard_call(self.runner, command)          # the central guard, while the key is still held (b.start checks again after)
        b.say('$ ' + ' '.join(shlex.quote(w) for w in command[:12]) + (' ...' if len(command) > 12 else '') + ' (key on stdin)')
        data = (b.take_key() + '\n').encode('utf-8')     # single use: from here the backend holds no key, whatever this call does
        del key
        proc = failed = None
        try:
            proc = b.start(self.runner, command, data)
        except Exception as error:      # the runner's own failure: only its type, since its text could echo stdin
            failed = type(error).__name__
        del data                        # raised outside the except: no traceback keeps the runner's error or the key's bytes
        if failed: raise b.error(f'the lead did not start: {failed}')
        lead = LeadProcess(self, proc, limit_s)
        self.leads.append(lead)
        return lead

    @scrubbed
    def fetch(self, into):
        """The working folder back into `into`, read from the -work volume through the -files container (docker cp <c>:/work -, a tar
        of work/...): regular files and folders only (links, devices, unsafe names and anything outside work/ are skipped)."""
        self.backend.guard('the fetch target path', str(into))
        code, out, err = self.backend.call(self.runner, ['docker', 'cp', f'{self.files}:{WORK_MOUNT}', '-'], timeout=1800)
        if code != 0: raise self.backend.error(f'fetch failed (exit {code}): {err[-200:]}')
        into = Path(into)
        into.mkdir(parents=True, exist_ok=True)
        real_into = os.path.realpath(into)
        top = WORK_MOUNT.strip('/')
        skipped = []
        with tarfile.open(fileobj=io.BytesIO(out)) as tar:
            for member in tar:
                if self.backend.holds_key(member.name, member.linkname or ''):     # the lead knows the key: no local file is named with it
                    skipped.append('<a name holding the key>'); continue
                parts = [p for p in PurePosixPath(member.name).parts if p not in ('', '.')]
                if parts[:1] != [top] or member.name.startswith('/'):
                    skipped.append(member.name); continue
                parts = parts[1:]
                if not parts: continue
                if (member.name.startswith('/') or '..' in parts or ':' in member.name or '\\' in member.name
                        or any(WINDOWS_RESERVED.fullmatch(p) or p.endswith(('.', ' ')) for p in parts)):
                    skipped.append(member.name); continue
                target = into.joinpath(*parts)
                if os.path.commonpath([real_into, os.path.realpath(target)]) != real_into:      # a link or junction already in `into`
                    skipped.append(member.name); continue
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target.is_symlink() or target.is_dir(): skipped.append(member.name); continue
                    target.write_bytes(tar.extractfile(member).read())
                    os.chmod(target, 0o755 if member.mode & 0o111 else 0o644)
                else:
                    skipped.append(member.name)
        if skipped: self.backend.say(f'fetch skipped {len(skipped)} entries that are not regular files: {skipped[:5]}')

    LISTINGS = (('containers', ['docker', 'ps', '-aq', '--filter'], ['docker', 'rm', '-f']),      # no -v: no volume is removed unlisted
                ('networks', ['docker', 'network', 'ls', '-q', '--filter'], ['docker', 'network', 'rm']),
                ('volumes', ['docker', 'volume', 'ls', '-q', '--filter'], ['docker', 'volume', 'rm']))

    def labelled(self):
        """{kind: [ID or name, ...]} of this run's containers, networks and volumes, each listed by `--filter label=<the run label>`
        only; raises when a listing fails or returns something that is not an ID or a name."""
        found = {}
        for kind, listing, _ in self.LISTINGS:
            code, out, err = self.backend.call(self.runner, listing + [f'label={self.label}'], timeout=120)
            if code != 0: raise SandboxDockerError(f'cannot list {kind} by label {self.label} (exit {code}): {err[-200:]}')
            words = out.decode('utf-8', 'replace').split()
            if not all(LISTED.fullmatch(w) for w in words):
                raise SandboxDockerError(f'the {kind} listing by label {self.label} returned an unexpected word')
            found[kind] = words
        return found

    @scrubbed
    def close(self):
        """Remove the run's containers, then networks, then volumes: each removal gets only what the listing by the run label returned
        (nothing on the server is removed by a path or a name of its own). Then count all three again: 0 left, or SandboxDockerError
        with the counts. A second call after a clean close does nothing."""
        if self.closed: return
        b = self.backend
        for lead in self.leads: lead.end_local()
        problems = []
        try:
            found = self.labelled()
        except SandboxDockerError as error:
            problems.append(str(error))
            found = {}
        for kind, _, removal in self.LISTINGS:      # containers first: a volume or network in use cannot be removed
            if found.get(kind):
                try:            # the IDs come only from the `--filter label=<run label>` listing in labelled()
                    b.write(self.runner, removal + found[kind])
                except SandboxDockerError as error:
                    problems.append(str(error))
        found = self.labelled()
        left = sum(len(v) for v in found.values())
        if left:
            raise SandboxDockerError(f'{left} item(s) with label {self.label} still on the server after close ('
                                     + ', '.join(f'{len(found[kind])} {kind}' for kind, _, _ in self.LISTINGS) + ')'
                                     + (f'; {problems[0][:200]}' if problems else ''))
        self.closed = True
        b.say(f'closed {self.run}: 0 items left with label {self.label}')


class LeadProcess:
    """The lead started in the container (over one ssh call): lines() of its stdout, stop(), wait(timeout); write() is for part B."""

    def __init__(self, session, proc, limit_s):
        self.session, self.proc = session, proc
        self.stopped = self.timed_out = False
        self._timer = None
        if limit_s:
            self._timer = threading.Timer(float(limit_s), self._limit)
            self._timer.daemon = True
            self._timer.start()

    def _limit(self):
        self.timed_out = True
        try:
            self.stop()
        except SandboxDockerError as error:
            self.session.backend.say(f'stop at the time limit failed: {error}')

    def lines(self):
        while True:
            raw = self.proc.stdout.readline()
            if not raw: break
            text = raw.decode('utf-8', 'replace').rstrip('\r\n')
            status = refused_status(text)
            if status: self.session.backend.key_refused(status)     # LUUKHOA (D4)
            yield self.session.backend.scrub(text)    # the lead knows the key: never passed on
        if self._timer is not None: self._timer.cancel()      # the lead's output ended: its time limit no longer applies

    def write(self, text):
        raise SandboxDockerError('LeadProcess.write is not available in the docker backend yet (part B)')

    @scrubbed
    def stop(self):
        """Kill the lead and every process of its container (docker kill), then end the local ssh process. A second call does nothing."""
        if self.stopped: return
        try:
            if not self.session.closed:
                self.session.backend.write(self.session.runner, ['docker', 'kill', self.session.lead])
        finally:
            self.stopped = True
            self.end_local()

    def end_local(self):
        if self._timer is not None: self._timer.cancel()
        try:
            if self.wait(0) is None: self.proc.kill()
        except OSError:
            pass

    def wait(self, timeout):
        try:
            code = self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
        if code is not None and self._timer is not None: self._timer.cancel()
        return code


def _register():
    """Decision D1: load sandbox_run by name and register `docker`; skip only when sandbox_run itself is missing."""
    name = __package__ + '.sandbox_run'
    try:
        sandbox_run = importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name != name: raise
        return False
    sandbox_run.register_backend('docker', DockerBackend)
    return True


REGISTERED = _register()
