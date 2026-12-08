"""sandbox_docker: the `docker` backend of `onecrew sandbox run` (contract SBXDOCKER). The lead session runs in a Docker container on a
server reached over ssh, behind the sandbox interface of part A (sandbox_run: available / open; launch / fetch / close; lines / write /
stop / wait).

Isolation (decision D2): images by ID only; every container runs with --cap-drop ALL, no-new-privileges, a non-root --user (the server
user's uid, refused when 0), memory and pids limits and the label onecrew.sbx=<run>; the lead's only network is an --internal network
whose one way out is the allow-list proxy container; no --privileged, no docker.sock, no published port. The working folder goes to the
server as a tar on stdin, into a folder named after the run; readonly_files go beside it, mounted :ro outside /work. close() removes by
the run's label (containers, networks) and the run's folder, then counts what is left: anything above 0 is an error.

The Claude key (decision D3) is read once from environ[TOKEN_VARIABLE] and removed from that mapping at once. It travels on the stdin of
exactly one runner call, the start of the lead (docker exec -i): its first stdin line, which the start script reads into a shell
variable, exports as CLAUDE_CODE_OAUTH_TOKEN of the claude process and unsets, then exec's claude. It never touches a file (no key file
on the server or in the container), and is never in an argv, a -e/--env, a file name, a log line or an error.
available() refuses, without calling the server, inside an AI session (AI_SESSION_MARKERS) and when the key is missing.

Retries live here, not in the runner: a listed read-only command that fails is sent once more; a write command is never sent twice and
its failure raises SandboxDockerError.

Registration (decision D1): at the end of this module, sandbox_run is loaded BY NAME and `docker` registered; only a missing sandbox_run
itself is skipped (the base of this contract has no part A), any other import error propagates."""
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
EXISTS_SCRIPT = 'if [ -e "$1" ]; then echo 1; else echo 0; fi'
# read-only commands, by their first words (or the exact sh -c script); only these are ever sent a second time, and never with stdin data
READ_ONLY = (('pwd',), ('id', '-u'), ('id', '-g'), ('df',), ('docker', 'image', 'inspect'), ('docker', 'ps'), ('docker', 'network', 'ls'),
             ('docker', 'logs'), ('tar', '-c'))
READ_ONLY_SCRIPTS = frozenset({EXISTS_SCRIPT})
# never sent in a docker run / exec / create (a second guard behind the argv this module builds)
FORBIDDEN_RUN = re.compile(r'^(--privileged|-p|--publish|-P|--publish-all|--cap-add|--device|--pid|--ipc|--uts|--userns)(=|$)|docker\.sock'
                           r'|^--(network|net)=?(host|container:)')

log_default = logging.getLogger('onecrew.sandbox_docker')


class SandboxDockerError(Exception):
    """A server step of the docker backend failed (the text never holds the key)."""


def read_only(argv, data=None):
    """True when argv is on the read-only list (and carries no stdin data): the only commands sent a second time after a failure."""
    if data is not None: return False
    words = tuple(str(w) for w in argv)
    if words[:2] == ('sh', '-c'): return len(words) > 2 and words[2] in READ_ONLY_SCRIPTS
    return any(words[:len(p)] == p for p in READ_ONLY)


class SshRunner:
    """The ssh layer (from the THUSBX runner): every server command is one ssh call, quoted with shlex; BatchMode, IdentitiesOnly, never a
    password. A call without data gets stdin DEVNULL (ssh never reads the console). No retry here: the backend decides."""

    def __init__(self, host, user, key_file, run=subprocess.run, popen=subprocess.Popen):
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
    log: a callable taking one line of text (default: the module's logger)."""

    def __init__(self, config=None, runner=None, environ=None, log=None):
        self.environ = os.environ if environ is None else environ
        self._key = _Key(self.environ.pop(TOKEN_VARIABLE)) if TOKEN_VARIABLE in self.environ else None   # read once, removed at once
        if self.environ is not os.environ and TOKEN_VARIABLE in os.environ:
            os.environ.pop(TOKEN_VARIABLE)      # given a copy: the process's own environment must not keep it for the ssh children either
        self._given_config = config
        self._runner = runner
        self._log = log if log is not None else log_default.info
        self._facts = None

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
    def scrub(self, text):
        text = str(text)
        if self._key is not None and self._key.text(): text = text.replace(self._key.text(), '<key>')
        return text

    def say(self, text):
        self._log(self.scrub(text))

    def call(self, runner, argv, data=None, timeout=600):
        """One server command; a read-only one (read_only) that fails is sent once more. Returns (exit, stdout bytes, stderr text);
        an exception of the runner on a write command becomes SandboxDockerError (exit -1 for a read-only one)."""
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
        """None when the backend can open a sandbox, else the reason (text). Never raises for a server that cannot be reached."""
        marker = next((name for name in AI_SESSION_MARKERS if name in self.environ), None)
        if marker:
            return ('running inside an AI session: the key is typed only in your own PowerShell window '
                    f'(this process has {marker} set)')
        config, reason = self.load_config()
        if reason: return reason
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

    def open(self, workdir, readonly_files):
        """A new sandbox holding a copy of workdir; readonly_files {name: local file} are mounted read-only outside /work."""
        reason = self.available()       # the image IDs and the floor are checked before every open
        if reason: raise SandboxDockerError('sandbox unavailable: ' + reason)
        names = dict(readonly_files or {})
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
    bad = [w for w in words[:words.index(target)] if FORBIDDEN_RUN.search(w)]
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
    """One sandbox: names onecrew-sbx-<run>-in / -out / -proxy / -lead, all labelled onecrew.sbx=<run>; server folder <home>/onecrew-sbx/<run>."""

    def __init__(self, backend, facts, workdir, readonly_files):
        self.backend, self.facts = backend, facts
        self.config, self.runner = facts['config'], facts['runner']
        self.run = time.strftime('%Y%m%d-%H%M%S') + '-' + secrets.token_hex(3)
        self.label = f'{LABEL}={self.run}'
        self.prefix = f'onecrew-sbx-{self.run}'
        self.base = str(PurePosixPath(facts['home']) / 'onecrew-sbx')
        self.folder = f'{self.base}/{self.run}'
        self.workdir, self.readonly_files = workdir, readonly_files
        self.network_in, self.network_out = self.prefix + '-in', self.prefix + '-out'
        self.proxy, self.lead = self.prefix + '-proxy', self.prefix + '-lead'
        self.user = f'{facts["uid"]}:{facts["gid"]}'
        self.closed = False
        self.leads = []

    def ro_path(self, name):
        return f'{RO_MOUNT}/{name}'

    def upload(self):
        """The working folder (work/) and the read-only files (ro/) as one tar on stdin into the run's server folder."""
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w', format=tarfile.PAX_FORMAT) as tar:
            for path, name in tree_files(self.workdir):
                tar.add(str(path), arcname='work/' + name, recursive=False)
            for name, path in sorted(self.readonly_files.items()):
                if not path.is_file(): raise self.backend.error(f'readonly file {name} is not a file: {path}')
                tar.add(str(path), arcname='ro/' + name, recursive=False)
        return buf.getvalue()

    def start(self):
        b, run = self.backend, self.runner
        b.write(run, ['mkdir', '-p', '-m', '700', self.base])
        b.write(run, ['mkdir', '-m', '700', self.folder])
        b.write(run, ['mkdir', '-p', self.folder + '/work', self.folder + '/ro'])
        b.write(run, ['tar', '-x', '--no-same-owner', '-C', self.folder], data=self.upload())     # ro/ is read-only by its :ro mount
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
                                '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', self.user,
                                '--memory', self.config['memory'], '--memory-swap', self.config['memory'],
                                '--pids-limit', str(self.config['pids']), '--tmpfs', '/tmp:rw,exec,nosuid,size=4g', *env,
                                '-v', f'{self.folder}/work:{WORK_MOUNT}', '-v', f'{self.folder}/ro:{RO_MOUNT}:ro', '-w', WORK_MOUNT,
                                self.config['image_id'], 'sleep', 'infinity'], self.config['image_id']))

    def wait_proxy(self, tries=40, pause=0.5):
        for _ in range(tries):
            code, out, err = self.backend.call(self.runner, ['docker', 'logs', self.proxy], timeout=60)
            if code == 0 and any(line.startswith(assets.PROXY_READY) for line in out.decode('utf-8', 'replace').splitlines()): return
            time.sleep(pause)
        raise SandboxDockerError(f'the proxy {self.proxy} did not say {assets.PROXY_READY}')

    def launch(self, argv, env, limit_s):
        """Start the lead in the container: the key goes as the first stdin line of this one call (the start), never into a file."""
        b = self.backend
        if self.closed: raise b.error('the sandbox is closed')
        if self.leads: raise b.error('one lead per sandbox: stop() ends the whole lead container')
        key = b._key.text() if b._key is not None else ''
        if not key: raise b.error(f'no Claude key ({TOKEN_VARIABLE})')
        if '\n' in key or '\r' in key or '\0' in key: raise b.error(f'the Claude key ({TOKEN_VARIABLE}) must be one line')
        words = []
        for word in map(str, argv):
            unknown = [n for n in RO_REFERENCE.findall(word) if n not in self.readonly_files]
            if unknown: raise b.error(f'argv names readonly files that were not given: {unknown[:3]}')
            words.append(RO_REFERENCE.sub(lambda m: self.ro_path(m.group(1)), word))
        if any(key in w for w in words): raise b.error('the lead argv holds the key: refused')
        pairs = []
        for name, value in (env or {}).items():
            if name in AI_SESSION_MARKERS or name in (TOKEN_VARIABLE, LEAD_TOKEN_VARIABLE):
                b.say(f'lead variable {name} left out'); continue
            if not ENV_NAME.fullmatch(str(name)): raise b.error(f'lead variable name refused: {name!r}')
            if key in str(value): raise b.error(f'lead variable {name} holds the key: refused')
            pairs += ['-e', f'{name}={value}']
        # every check before the key leaves this process; the key then travels only as stdin of this one start, so nothing is left to remove
        command = check_run(['docker', 'exec', '-i', '-w', WORK_MOUNT, *pairs, self.lead, 'sh', '-c', START_SCRIPT, 'lead', *words],
                            self.lead, b.scrub)
        b.say('$ ' + ' '.join(shlex.quote(w) for w in command[:12]) + (' ...' if len(command) > 12 else '') + ' (key on stdin)')
        try:
            proc = self.runner.start(command, data=(key + '\n').encode('utf-8'))
        except Exception as error:      # the runner's own failure: only its type, since its text could echo stdin
            raise b.error(f'the lead did not start: {type(error).__name__}') from None
        lead = LeadProcess(self, proc, limit_s)
        self.leads.append(lead)
        return lead

    def fetch(self, into):
        """The working folder back into `into`: regular files and folders only (links, devices and unsafe names are skipped)."""
        code, out, err = self.backend.call(self.runner, ['tar', '-c', '-C', self.folder + '/work', '.'], timeout=1800)
        if code != 0: raise self.backend.error(f'fetch failed (exit {code}): {err[-200:]}')
        into = Path(into)
        into.mkdir(parents=True, exist_ok=True)
        real_into = os.path.realpath(into)
        skipped = []
        with tarfile.open(fileobj=io.BytesIO(out)) as tar:
            for member in tar:
                parts = [p for p in PurePosixPath(member.name).parts if p not in ('', '.')]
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

    def labelled(self):
        """(container IDs, network IDs, run folder present) for this run's label; raises when a listing fails."""
        b = self.backend
        found = []
        for argv in (['docker', 'ps', '-aq', '--filter', f'label={self.label}'], ['docker', 'network', 'ls', '-q', '--filter', f'label={self.label}']):
            code, out, err = b.call(self.runner, argv, timeout=120)
            if code != 0: raise SandboxDockerError(f'cannot list {argv[1]} by label {self.label} (exit {code}): {err[-200:]}')
            found.append(out.decode('utf-8', 'replace').split())
        code, out, err = b.call(self.runner, ['sh', '-c', EXISTS_SCRIPT, 'sh', self.folder], timeout=60)
        if code != 0 or out.strip() not in (b'0', b'1'): raise SandboxDockerError(f'cannot see the run folder (exit {code}): {err[-200:]}')
        return found[0], found[1], out.strip() == b'1'

    def close(self):
        """Remove the run's containers, networks and folder by its label and name, then count: 0 left, or SandboxDockerError with the
        count. A second call after a clean close does nothing."""
        if self.closed: return
        b = self.backend
        for lead in self.leads: lead.end_local()
        problems, folder = [], True         # a failed listing still removes the run folder (rm -rf of a missing folder is fine)
        try:
            containers, networks, folder = self.labelled()
            if containers: b.write(self.runner, ['docker', 'rm', '-fv', *containers])
            if networks: b.write(self.runner, ['docker', 'network', 'rm', *networks])
        except SandboxDockerError as error:
            problems.append(str(error))
        if folder:      # the lead may leave read-only folders (a module cache): make them writable for their owner, then remove
            for argv in (['chmod', '-R', 'u+w', self.folder], ['rm', '-rf', '--one-file-system', self.folder]):
                try:
                    b.write(self.runner, argv)
                except SandboxDockerError as error:
                    problems.append(str(error))
        containers, networks, folder = self.labelled()
        left = len(containers) + len(networks) + int(folder)
        if left:
            raise SandboxDockerError(f'{left} item(s) with label {self.label} still on the server after close '
                                     f'({len(containers)} containers, {len(networks)} networks, folder {int(folder)})'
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
            yield raw.decode('utf-8', 'replace').rstrip('\r\n')
        if self._timer is not None: self._timer.cancel()      # the lead's output ended: its time limit no longer applies

    def write(self, text):
        raise SandboxDockerError('LeadProcess.write is not available in the docker backend yet (part B)')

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
