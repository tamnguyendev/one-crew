"""Contract SBXDOCKER: the `docker` sandbox backend (onecrew/v2/sandbox_docker.py). Every case uses a fake ssh runner that records each
server argv and its stdin data, a private environ dict and temporary folders: no ssh, no docker, no server, no key, no provider.
The module is imported INSIDE each case (load), so on a tree without it every A case fails by assertion, not by an import error."""
import contextlib
import importlib
import importlib.abc
import importlib.util
import io
import json
import os
import secrets
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = 'onecrew.v2.sandbox_docker'
RUN_MODULE = 'onecrew.v2.sandbox_run'
MISSING_DEPENDENCY = 'onecrew_sbx_test_missing_dependency'
GIB = 1024 ** 3
KEY = 'test-key-' + secrets.token_hex(20)        # a made-up key: never a real one, never key-shaped for a provider
LEAD_ID, PROXY_ID = 'sha256:' + 'a' * 64, 'sha256:' + 'b' * 64
CONFIG = {'host': 'sbx.example.invalid', 'user': 'sbxuser', 'key_file': 'C:/keys/sbx-test-key', 'image_id': LEAD_ID,
          'proxy_image_id': PROXY_ID, 'allow': ['api.anthropic.com', 'pypi.org'], 'min_free_gb': 20, 'memory': '8g', 'pids': 512}


class FakeStdout:
    """The lead's stdout: readline() gives the next line, then b'' (and the process ends)."""

    def __init__(self, proc, lines):
        self.proc, self.lines = proc, list(lines)

    def readline(self):
        if self.lines: return self.lines.pop(0)
        self.proc.running = False
        return b''


class FakeProc:
    def __init__(self, lines, code=0):
        self.stdout = FakeStdout(self, lines)
        self.code, self.running, self.killed = code, True, False

    def wait(self, timeout=None):
        if self.running: raise subprocess.TimeoutExpired('ssh', timeout)
        return self.code

    def kill(self):
        self.killed, self.running, self.code = True, False, -9


class FakeRunner:
    """Answers server commands by their first words; `answers` {prefix tuple: [(exit, out, err) or exception, ...]} come first."""

    def __init__(self, answers=None, free=100 * GIB, tar=b'', lines=()):
        self.calls, self.starts, self.removed = [], [], set()
        self.answers, self.free, self.tar, self.lines = answers or {}, free, tar, lines

    def call(self, argv, data=None, timeout=None):
        argv = list(argv)
        self.calls.append((argv, data))
        for prefix, queue in self.answers.items():
            if tuple(argv[:len(prefix)]) == prefix and queue:
                answer = queue.pop(0)
                if isinstance(answer, Exception): raise answer
                return answer
        w = argv
        if w == ['pwd']: return 0, b'/home/sbxuser\n', b''
        if w[:1] == ['id']: return 0, b'1500\n', b''
        if w[:3] == ['docker', 'image', 'inspect']: return 0, (w[-1] + '\n').encode(), b''
        if w[:1] == ['df']: return 0, b'Avail\n%d\n' % self.free, b''
        if w[:2] == ['docker', 'logs']: return 0, b'READY 3128 allow: api.anthropic.com pypi.org\n', b''
        if w[:2] == ['docker', 'ps']: return 0, b'' if 'containers' in self.removed else b'c1\nc2\n', b''
        if w[:3] == ['docker', 'network', 'ls']: return 0, b'' if 'networks' in self.removed else b'n1\nn2\n', b''
        if w[:3] == ['docker', 'volume', 'ls']: return 0, b'' if 'volumes' in self.removed else b'v1\nv2\n', b''
        if w[:2] == ['docker', 'cp'] and data is None: return 0, self.tar, b''
        if w[:2] == ['docker', 'rm']: self.removed.add('containers')
        if w[:3] == ['docker', 'network', 'rm']: self.removed.add('networks')
        if w[:3] == ['docker', 'volume', 'rm']: self.removed.add('volumes')
        return 0, b'id\n', b''

    def start(self, argv, data=None):
        self.calls.append((list(argv), data))
        proc = FakeProc(self.lines)
        self.starts.append(proc)
        return proc

    def argvs(self, *prefix):
        return [argv for argv, _ in self.calls if tuple(argv[:len(prefix)]) == prefix]


def after(argv, flag):
    """Every value that follows `flag` in argv."""
    return [argv[i + 1] for i, w in enumerate(argv[:-1]) if w == flag]


class BrokenLoader(importlib.abc.Loader):
    """A sandbox_run that exists but fails on a missing dependency of its own."""

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        importlib.import_module(MISSING_DEPENDENCY)


class BrokenFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        return importlib.util.spec_from_loader(name, BrokenLoader()) if name == RUN_MODULE else None


class SandboxDocker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.work = self.tmp / 'work'
        (self.work / 'sub').mkdir(parents=True)
        (self.work / 'a.txt').write_text('alpha', encoding='utf-8')
        (self.work / 'sub' / 'b.txt').write_text('beta', encoding='utf-8')
        self.rules = self.tmp / 'rules.md'
        self.rules.write_text('shared rules', encoding='utf-8')
        self.records = []

    def load(self):
        try:
            return importlib.import_module(MODULE)
        except ImportError as error:
            self.fail(f'{MODULE} does not import: {type(error).__name__}: {error}')

    @contextlib.contextmanager
    def fresh(self, run_module):
        """Import the module anew with sys.modules[RUN_MODULE] set to run_module (a stand-in, or None for "not importable")."""
        saved = {name: sys.modules.get(name, False) for name in (MODULE, RUN_MODULE)}
        sys.modules.pop(MODULE, None)
        sys.modules[RUN_MODULE] = run_module
        try:
            yield self.load()
        finally:
            for name, module in saved.items():
                if module is False: sys.modules.pop(name, None)
                else: sys.modules[name] = module

    def backend(self, sd, runner=None, environ=None, config=CONFIG, **kw):
        environ = {sd.TOKEN_VARIABLE: KEY} if environ is None else environ
        return sd.DockerBackend(config=config, runner=runner if runner is not None else FakeRunner(**kw), environ=environ,
                                log=self.records.append)

    def opened(self, sd, **kw):
        b = self.backend(sd, **kw)
        session = b.open(self.work, {'rules': self.rules})
        return b, session

    def lead_run(self, runner):
        return next(a for a in runner.argvs('docker', 'run') if any(w.endswith('-lead') for w in after(a, '--name')))

    def proxy_run(self, runner):
        return next(a for a in runner.argvs('docker', 'run') if any(w.endswith('-proxy') for w in after(a, '--name')))

    # registration (decision D1)
    def test_registers_when_sandbox_run_present(self):
        # a stand-in sandbox_run in sys.modules: importing the module calls its register_backend('docker', DockerBackend)
        seen = []
        stand_in = types.ModuleType(RUN_MODULE)
        stand_in.register_backend = lambda name, factory: seen.append((name, factory))
        with self.fresh(stand_in) as sd:
            self.assertEqual(seen, [('docker', sd.DockerBackend)])
            self.assertTrue(sd.REGISTERED)

    def test_loads_without_sandbox_run(self):
        # sandbox_run not importable: the module loads, registers nothing, and DockerBackend works directly
        with self.fresh(None) as sd:
            self.assertFalse(sd.REGISTERED)
            self.assertIsNone(self.backend(sd).available())

    def test_broken_sandbox_run_propagates(self):
        # sandbox_run exists but fails on a missing dependency: that import error propagates (only a missing sandbox_run is skipped)
        self.load()
        saved = {name: sys.modules.get(name, False) for name in (MODULE, RUN_MODULE)}
        finder = BrokenFinder()
        sys.meta_path.insert(0, finder)
        sys.modules.pop(MODULE, None)
        sys.modules.pop(RUN_MODULE, None)
        try:
            with self.assertRaises(ModuleNotFoundError) as caught:
                importlib.import_module(MODULE)
            self.assertEqual(caught.exception.name, MISSING_DEPENDENCY)
        finally:
            sys.meta_path.remove(finder)
            for name, module in saved.items():
                if module is False: sys.modules.pop(name, None)
                else: sys.modules[name] = module

    # configuration and available()
    def test_reads_config_from_localappdata(self):
        # environ LOCALAPPDATA=<tmp>: <tmp>/OneCrew/sandbox-docker.json is the configuration the backend uses
        sd = self.load()
        self.assertEqual(sd.CONFIG_NAME, 'sandbox-docker.json')
        (self.tmp / 'OneCrew').mkdir()
        (self.tmp / 'OneCrew' / sd.CONFIG_NAME).write_text(json.dumps(CONFIG), encoding='utf-8')
        runner = FakeRunner()
        b = self.backend(sd, runner=runner, environ={'LOCALAPPDATA': str(self.tmp), sd.TOKEN_VARIABLE: KEY}, config=None)
        self.assertEqual(b.config, CONFIG)
        self.assertIsNone(b.available())
        self.assertEqual([a[-1] for a in runner.argvs('docker', 'image', 'inspect')], [LEAD_ID, PROXY_ID])

    def test_available_missing_config(self):
        # no configuration file, or one lacking a key: available() gives a reason and the runner is never called
        sd = self.load()
        runner = FakeRunner()
        b = self.backend(sd, runner=runner, environ={'LOCALAPPDATA': str(self.tmp), sd.TOKEN_VARIABLE: KEY}, config=None)
        reason = b.available()
        self.assertIsInstance(reason, str)
        self.assertIn('configuration', reason)
        lacking = {k: v for k, v in CONFIG.items() if k != 'allow'}
        reason = self.backend(sd, runner=runner, config=lacking).available()
        self.assertIn('allow', reason or '')
        self.assertEqual(runner.calls, [])

    def test_available_wrong_image_id(self):
        # the server's image differs from the configured sha256 id: a reason naming the image
        sd = self.load()
        runner = FakeRunner({('docker', 'image', 'inspect'): [(0, ('sha256:' + 'c' * 64 + '\n').encode(), b'')]})
        reason = self.backend(sd, runner=runner).available()
        self.assertIn('image_id', reason or '')
        bad = dict(CONFIG, image_id='lead:latest')
        self.assertIn('image_id', self.backend(sd, config=bad).available() or '')

    def test_available_ssh_unreachable(self):
        # the runner answers exit 255 (ssh cannot connect): a reason, not an exception
        sd = self.load()
        runner = FakeRunner({('pwd',): [(255, b'', b'connect timed out'), (255, b'', b'connect timed out')]})
        reason = self.backend(sd, runner=runner).available()
        self.assertIn('ssh', reason or '')
        self.assertEqual(len(runner.argvs('pwd')), 2)

    def test_available_low_disk(self):
        # free space on the server below min_free_gb: a reason with the numbers
        sd = self.load()
        reason = self.backend(sd, free=3 * GIB).available()
        self.assertIn('GiB', reason or '')
        self.assertIn('20', reason or '')

    def test_available_refuses_ai_session(self):
        # any name of AI_SESSION_MARKERS in environ: a reason about the AI session, and no server call at all
        sd = self.load()
        self.assertGreaterEqual(len(sd.AI_SESSION_MARKERS), 4)
        for name in sd.AI_SESSION_MARKERS:
            runner = FakeRunner()
            reason = self.backend(sd, runner=runner, environ={name: '', sd.TOKEN_VARIABLE: KEY}).available()
            self.assertIn('AI session', reason or '', name)
            self.assertIn('PowerShell', reason or '', name)
            self.assertEqual(runner.calls, [], name)

    def test_available_refuses_without_token(self):
        # environ lacks TOKEN_VARIABLE: a reason naming the variable, no server call
        sd = self.load()
        self.assertEqual(sd.TOKEN_VARIABLE, 'ONECREW_SBX_CLAUDE_TOKEN')
        runner = FakeRunner()
        reason = self.backend(sd, runner=runner, environ={}).available()
        self.assertIn(sd.TOKEN_VARIABLE, reason or '')
        self.assertEqual(runner.calls, [])

    def test_token_removed_from_environ(self):
        # once read, the key variable is gone from the mapping given to the backend (other variables stay), and the backend's repr hides it
        sd = self.load()
        environ = {sd.TOKEN_VARIABLE: KEY, 'OTHER': 'x'}
        b = self.backend(sd, environ=environ)
        self.assertEqual(environ, {'OTHER': 'x'})
        self.assertNotIn(KEY, repr(vars(b)))
        self.assertIsNone(b.available())

    # isolation (decision D2)
    def test_run_flags_isolation(self):
        # the lead's docker run: cap-drop ALL, no-new-privileges, non-root --user, memory/pids limits, the run's label, image by id;
        # no --privileged, no docker.sock (the proxy container is held to the same rules)
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        for argv, image in ((self.lead_run(runner), LEAD_ID), (self.proxy_run(runner), PROXY_ID)):
            self.assertEqual(after(argv, '--cap-drop'), ['ALL'])
            self.assertEqual(after(argv, '--security-opt'), ['no-new-privileges'])
            users = after(argv, '--user')
            self.assertEqual(len(users), 1)
            self.assertNotIn(users[0].split(':')[0], ('0', 'root', ''))
            self.assertTrue(after(argv, '--memory') and after(argv, '--pids-limit'))
            self.assertIn(f'onecrew.sbx={session.run}', after(argv, '--label'))
            self.assertIn(image, argv)
            self.assertNotIn('--privileged', argv)
            self.assertFalse([w for w in argv if 'docker.sock' in w])
        lead = self.lead_run(runner)
        self.assertEqual((after(lead, '--memory'), after(lead, '--pids-limit')), (['8g'], ['512']))
        self.assertEqual(after(lead, '--user'), ['1500:1500'])

    def test_internal_network_and_proxy(self):
        # open: an --internal network and an egress one, both labelled; the proxy (its image id, the allow list) on both;
        # the lead joins only the internal network and reaches out only through the proxy
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        creates = runner.argvs('docker', 'network', 'create')
        internal = [a for a in creates if '--internal' in a]
        self.assertEqual(len(internal), 1)
        for argv in creates: self.assertIn(f'onecrew.sbx={session.run}', after(argv, '--label'))
        proxy = self.proxy_run(runner)
        self.assertIn(PROXY_ID, proxy)
        for host in CONFIG['allow']: self.assertIn(host, proxy)
        self.assertEqual(after(proxy, '--network'), [internal[0][-1]])
        self.assertEqual(after(proxy, '--network-alias'), ['proxy'])
        self.assertEqual(len(runner.argvs('docker', 'network', 'connect')), 1)
        lead = self.lead_run(runner)
        self.assertEqual(after(lead, '--network'), [internal[0][-1]])
        self.assertTrue([e for e in after(lead, '-e') if e.startswith('HTTPS_PROXY=http://proxy:')])

    def test_readonly_files_outside_workdir(self):
        # readonly_files go to a :ro mount outside the /work mount; "{ro:<name>}" in argv becomes that path; an unknown name is refused
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        mounts = after(self.lead_run(runner), '-v')
        work = [m for m in mounts if m.endswith(':/work')]
        ro = [m for m in mounts if m.endswith(':ro')]
        self.assertEqual((len(work), len(ro)), (1, 1))
        target = ro[0].rsplit(':', 2)[1]
        self.assertFalse(target == '/work' or target.startswith('/work/'))
        copies = {argv[-1].rsplit(':', 1)[1]: data for argv, data in runner.calls if argv[:4] == ['docker', 'cp', '-a', '-']}
        self.assertEqual(sorted(copies), ['/ro', '/work'])
        ro_tar = tarfile.open(fileobj=io.BytesIO(copies['/ro']))
        self.assertIn('rules', ro_tar.getnames())
        self.assertFalse([m.name for m in ro_tar if m.isfile() and m.mode & 0o222])
        work_tar = tarfile.open(fileobj=io.BytesIO(copies['/work']))
        self.assertIn('a.txt', work_tar.getnames())
        self.assertEqual({(m.uid, m.gid) for m in work_tar}, {(1500, 1500)})
        with self.assertRaises(sd.SandboxDockerError):
            session.launch(['claude', '{ro:other}'], {}, None)
        self.assertEqual(runner.starts, [])
        session.launch(['claude', '--rules', '{ro:rules}', '--x={ro:rules}'], {}, None)
        started = runner.calls[-1][0]
        self.assertIn(f'{target}/rules', started)
        self.assertIn(f'--x={target}/rules', started)
        self.assertFalse([w for w in started if '{ro:' in w])

    def test_token_only_on_stdin(self):
        # the key is in no remote argv (no -e/--env, no file name), in the stdin data of exactly one runner call, and in no
        # exception text or log record, even when the server echoes it in an error
        sd = self.load()
        runner = FakeRunner({('docker', 'kill'): [(1, b'', ('kill failed near ' + KEY).encode())]})
        b, session = self.opened(sd, runner=runner)
        lead = session.launch(['claude', '-p', 'hello'], {'LANG': 'C.UTF-8', sd.TOKEN_VARIABLE: KEY}, None)
        for argv, _ in runner.calls:
            self.assertFalse([w for w in argv if KEY in str(w)], argv[:3])
            env = after(argv, '-e') + after(argv, '--env')
            self.assertFalse([e for e in env if e.split('=')[0] in (sd.TOKEN_VARIABLE, 'CLAUDE_CODE_OAUTH_TOKEN')])
        carrying = [(argv, data) for argv, data in runner.calls if data is not None and KEY.encode() in data]
        self.assertEqual(len(carrying), 1)
        self.assertEqual(carrying[0][0][:3], ['docker', 'exec', '-i'])
        with self.assertRaises(sd.SandboxDockerError) as caught:
            lead.stop()
        self.assertNotIn(KEY, str(caught.exception))
        self.assertTrue(self.records)
        self.assertFalse([r for r in self.records if KEY in r])

    # the lead
    def test_launch_lines_and_wait(self):
        # lines() gives the lead's stdout lines without the newline and ends with the process; wait() is None while it runs, then the code
        sd = self.load()
        runner = FakeRunner(lines=[b'{"type":"system"}\n', b'{"type":"result"}\r\n'])
        b, session = self.opened(sd, runner=runner)
        lead = session.launch(['claude', '-p', 'x'], {}, None)
        self.assertIsNone(lead.wait(0))
        self.assertEqual(list(lead.lines()), ['{"type":"system"}', '{"type":"result"}'])
        self.assertEqual(lead.wait(5), 0)

    def test_stop_kills_lead(self):
        # stop(): docker kill of the lead container (the lead and all its children) and the local ssh process ended
        sd = self.load()
        runner = FakeRunner(lines=[b'{}\n'])
        b, session = self.opened(sd, runner=runner)
        lead = session.launch(['claude'], {}, None)
        lead.stop()
        self.assertEqual(runner.argvs('docker', 'kill'), [['docker', 'kill', session.lead]])
        self.assertTrue(runner.starts[0].killed)

    def test_fetch_regular_files_only(self):
        # fetch(into): the work folder comes back as regular files; links and names leaving the folder are skipped
        sd = self.load()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w') as tar:
            for name, data in (('work/a.txt', b'one'), ('work/sub/b.txt', b'two'), ('work/../escape.txt', b'bad'), ('other.txt', b'bad')):
                info = tarfile.TarInfo(name); info.size = len(data); tar.addfile(info, io.BytesIO(data))
            link = tarfile.TarInfo('work/link'); link.type, link.linkname = tarfile.SYMTYPE, '/etc/passwd'; tar.addfile(link)
            hard = tarfile.TarInfo('work/hard'); hard.type, hard.linkname = tarfile.LNKTYPE, 'work/a.txt'; tar.addfile(hard)
        runner = FakeRunner(tar=buf.getvalue())
        b, session = self.opened(sd, runner=runner)
        into = self.tmp / 'back' / 'w'
        session.fetch(into)
        self.assertEqual((into / 'a.txt').read_bytes(), b'one')
        self.assertEqual((into / 'sub' / 'b.txt').read_bytes(), b'two')
        self.assertFalse(os.path.lexists(into / 'link'))
        self.assertFalse(os.path.lexists(into / 'hard'))
        self.assertFalse((self.tmp / 'back' / 'escape.txt').exists())
        self.assertFalse((into / 'other.txt').exists())
        self.assertEqual([a for a, d in runner.calls if a[:2] == ['docker', 'cp'] and d is None], [['docker', 'cp', session.files + ':/work', '-']])

    # cleanup
    def test_close_removes_by_label_and_counts(self):
        # close(): containers, networks and volumes listed by the run's label only, each removal gets exactly what its listing returned,
        # then a count of all three that must be 0; nothing is ever made or removed on the server by a path; something left is an error
        sd = self.load()
        empty = io.BytesIO()
        tarfile.open(fileobj=empty, mode='w').close()
        runner = FakeRunner(lines=[b'{}\n'], tar=empty.getvalue())
        b, session = self.opened(sd, runner=runner)
        session.launch(['claude'], {}, None).stop()
        session.fetch(self.tmp / 'back')
        session.close()
        label = f'label=onecrew.sbx={session.run}'
        self.assertEqual(runner.argvs('docker', 'ps'), [['docker', 'ps', '-aq', '--filter', label]] * 2)
        self.assertEqual(runner.argvs('docker', 'network', 'ls'), [['docker', 'network', 'ls', '-q', '--filter', label]] * 2)
        self.assertEqual(runner.argvs('docker', 'volume', 'ls'), [['docker', 'volume', 'ls', '-q', '--filter', label]] * 2)
        removals = [a for a, _ in runner.calls if 'rm' in a[:3] or 'prune' in a]
        self.assertEqual(removals, [['docker', 'rm', '-f', 'c1', 'c2'], ['docker', 'network', 'rm', 'n1', 'n2'],
                                    ['docker', 'volume', 'rm', 'v1', 'v2']])
        self.assertFalse([a for a, _ in runner.calls if a[0] != 'docker' and a[0] not in ('pwd', 'id', 'df')])
        for argv in runner.argvs('docker', 'volume', 'create'): self.assertIn(f'onecrew.sbx={session.run}', after(argv, '--label'))
        stuck = FakeRunner({('docker', 'ps'): [(0, b'c9\n', b'')] * 3})
        b, session = self.opened(sd, runner=stuck)
        with self.assertRaises(sd.SandboxDockerError) as caught:
            session.close()
        self.assertIn('1 item', str(caught.exception))

    def test_close_twice_safe(self):
        # a second close() after a clean one: no error and no second removal
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        session.close()
        count = len(runner.calls)
        session.close()
        self.assertEqual(len(runner.calls), count)

    def test_write_not_retried_read_retried_once(self):
        # a failing write command is sent once and raises; a failing listed read-only command is sent a second time and its answer used
        sd = self.load()
        runner = FakeRunner({('docker', 'network', 'create'): [(1, b'', b'no room')]})
        with self.assertRaises(sd.SandboxDockerError):
            self.opened(sd, runner=runner)
        self.assertEqual(len(runner.argvs('docker', 'network', 'create')), 1)
        runner = FakeRunner({('docker', 'image', 'inspect'): [(1, b'', b'daemon busy')]})
        self.assertIsNone(self.backend(sd, runner=runner).available())
        self.assertEqual([a[-1] for a in runner.argvs('docker', 'image', 'inspect')], [LEAD_ID, LEAD_ID, PROXY_ID])

    # control
    def test_cli_does_not_import_backend(self):
        # importing onecrew.v2.cli does not load onecrew.v2.sandbox_docker: the backend is loaded on demand only
        code = ('import sys\nsys.path.insert(0, sys.argv[1])\nimport onecrew.v2.cli\n'
                f'print({MODULE!r} in sys.modules)\n')
        env = {'PATH': os.path.dirname(sys.executable)}       # the case's own small environment, not the process's: what Python needs
        if os.name == 'nt':     # Windows needs these two to start Python and its shell libraries (without SYSTEMDRIVE they write caches
            import ctypes       # under a literal %SystemDrive% folder in the cwd); the Windows folder comes from the system, not os.environ
            buf = ctypes.create_unicode_buffer(260)
            size = ctypes.windll.kernel32.GetWindowsDirectoryW(buf, 260)
            env['SYSTEMROOT'] = buf.value if 0 < size < 260 else r'C:\Windows'
            env['SYSTEMDRIVE'] = os.path.splitdrive(env['SYSTEMROOT'])[0] or 'C:'
        done = subprocess.run([sys.executable, '-I', '-c', code, str(ROOT)], capture_output=True, text=True, cwd=str(self.tmp), timeout=300,
                              env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        self.assertEqual(done.stdout.strip().splitlines()[-1], 'False')

    # more of the same module (not in the checker's list)
    def test_ssh_runner_quotes_and_closes_stdin(self):
        # SshRunner: one ssh call per command, the server words quoted, stdin DEVNULL without data, data as input otherwise
        sd = self.load()
        seen = []
        done = types.SimpleNamespace(returncode=0, stdout=b'ok', stderr=b'')
        runner = sd.SshRunner('sbx.example.invalid', 'sbxuser', 'C:/keys/sbx-test-key', run=lambda argv, **kw: seen.append((argv, kw)) or done)
        self.assertEqual(runner.call(['echo', 'a b']), (0, b'ok', b''))
        runner.call(['tar', '-x'], data=b'payload')
        self.assertEqual(seen[0][0][-1], "echo 'a b'")
        self.assertIn('BatchMode=yes', seen[0][0])
        self.assertIs(seen[0][1]['stdin'], subprocess.DEVNULL)
        self.assertEqual(seen[1][1]['input'], b'payload')
        self.assertNotIn('stdin', seen[1][1])

    def test_key_never_in_a_file(self):
        # the key is the first stdin line of the lead's start itself (docker exec -i), read into a variable: no call writes or removes a
        # key file; a failed start leaves nothing behind and its error holds no key; a key of more than one line is refused before sending
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        before = len(runner.calls)
        session.launch(['claude', '-p', 'x'], {}, None)
        self.assertEqual(len(runner.calls), before + 1)
        argv, data = runner.calls[-1]
        self.assertEqual(argv[:3], ['docker', 'exec', '-i'])
        self.assertEqual(data, (KEY + '\n').encode())
        script = argv[argv.index('-c') + 1]
        self.assertIn('read -r', script)
        self.assertFalse([w for w in ('cat ', '>', 'rm ', '/tmp/') if w in script], script)
        runner2 = FakeRunner()
        b2, session2 = self.opened(sd, runner=runner2)
        runner2.start = lambda argv, data=None: (_ for _ in ()).throw(OSError('ssh gone ' + KEY))
        before = len(runner2.calls)
        with self.assertRaises(sd.SandboxDockerError) as caught:
            session2.launch(['claude'], {}, None)
        self.assertNotIn(KEY, str(caught.exception))
        self.assertEqual(len(runner2.calls), before)
        runner3 = FakeRunner()
        b3, session3 = self.opened(sd, runner=runner3)
        b3._key = sd._Key(KEY + '\nsecond')
        with self.assertRaises(sd.SandboxDockerError) as caught:
            session3.launch(['claude'], {}, None)
        self.assertNotIn(KEY, str(caught.exception))
        self.assertEqual(runner3.starts, [])

    def test_refused_lead_variable_never_reaches_the_key(self):
        # a lead variable whose NAME or VALUE holds the key is refused before the key is sent; the text holds no key
        sd = self.load()
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        for env in ({KEY: 'x'}, {'LANG': 'a' + KEY}, {'K_' + KEY.replace('-', '_'): 'x'}):
            if 'K_' in next(iter(env)): b._key = sd._Key(KEY.replace('-', '_'))       # a key that would make a valid variable name
            with self.assertRaises(sd.SandboxDockerError) as caught:
                session.launch(['claude'], env, None)
            self.assertNotIn(b._key.text(), str(caught.exception))
            self.assertNotIn(KEY, str(caught.exception))
            self.assertIsNotNone(b._key)        # refused before sending: the key was not spent
        self.assertEqual(runner.starts, [])
        self.assertFalse([data for argv, data in runner.calls if data is not None and KEY.encode() in data])

    def test_key_sent_once_per_backend(self):
        # the key is single use: after the one runner call that carries it (even a failed one) the backend holds no key; a second
        # launch, in the same session or another one of the same backend, and a later open() refuse with a reason and send nothing
        sd = self.load()
        runner = FakeRunner()
        b, first = self.opened(sd, runner=runner)
        second = b.open(self.work, {})
        first.launch(['claude'], {}, None)
        self.assertIsNone(b._key)
        self.assertNotIn(KEY, repr(vars(b)))
        with self.assertRaises(sd.SandboxDockerError) as caught:
            second.launch(['claude'], {}, None)
        self.assertIn('once', str(caught.exception))
        with self.assertRaises(sd.SandboxDockerError) as caught:
            b.open(self.work, {})
        self.assertIn('once', str(caught.exception))
        self.assertIn('once', b.available() or '')
        self.assertEqual(len(runner.starts), 1)
        self.assertEqual(len([d for a, d in runner.calls if d is not None and KEY.encode() in d]), 1)
        broken = FakeRunner()
        b, session = self.opened(sd, runner=broken)
        broken.start = lambda argv, data=None: (_ for _ in ()).throw(OSError('ssh gone'))
        with self.assertRaises(sd.SandboxDockerError):
            session.launch(['claude'], {}, None)
        self.assertIsNone(b._key)
        with self.assertRaises(sd.SandboxDockerError) as caught:
            session.launch(['claude'], {}, None)
        self.assertIn('once', str(caught.exception))
        self.assertEqual(b.scrub('x' + KEY + 'y'), 'x<key>y')       # still hidden in any later text

    def test_stop_twice_and_close_after_failed_close(self):
        # stop() a second time sends nothing; a close() that found items left can be called again and finishes the cleanup
        sd = self.load()
        runner = FakeRunner({('docker', 'ps'): [(0, b'c9\n', b''), (0, b'c9\n', b'')]})
        b, session = self.opened(sd, runner=runner)
        lead = session.launch(['claude'], {}, None)
        lead.stop()
        lead.stop()
        self.assertEqual(len(runner.argvs('docker', 'kill')), 1)
        with self.assertRaises(sd.SandboxDockerError):
            session.close()
        session.close()
        self.assertTrue(session.closed)

    def test_open_refused_when_unavailable(self):
        # open() checks availability first: inside an AI session it raises and sends nothing to the server
        sd = self.load()
        runner = FakeRunner()
        b = self.backend(sd, runner=runner, environ={sd.AI_SESSION_MARKERS[0]: '1', sd.TOKEN_VARIABLE: KEY})
        with self.assertRaises(sd.SandboxDockerError):
            b.open(self.work, {})
        self.assertEqual(runner.calls, [])

    def test_key_in_config_or_names_refused(self):
        # the key in any configured value (key_file, host, user, ...) or in the configuration path: available() gives a reason without
        # the key and makes no runner call; a readonly file name, a readonly file path, a working file name or the working folder path
        # holding the key is refused before anything is sent; the ssh login words are checked on every call; after the key was sent,
        # a call naming it is still refused, and a fetched entry named with it is skipped
        sd = self.load()
        for name, value in (('key_file', 'C:/keys/' + KEY), ('host', 'sbx-' + KEY + '.example.invalid'),
                            ('allow', ['pypi.org', 'x' + KEY + '.example.invalid'])):
            runner = FakeRunner()
            reason = self.backend(sd, runner=runner, config=dict(CONFIG, **{name: value})).available()
            self.assertIn(name, reason or '', name)
            self.assertNotIn(KEY, reason or '')
            self.assertEqual(runner.calls, [], name)
        (self.tmp / KEY / 'OneCrew').mkdir(parents=True)
        (self.tmp / KEY / 'OneCrew' / sd.CONFIG_NAME).write_text(json.dumps(CONFIG), encoding='utf-8')
        runner = FakeRunner()
        reason = self.backend(sd, runner=runner, config=None, environ={'LOCALAPPDATA': str(self.tmp / KEY), sd.TOKEN_VARIABLE: KEY}).available()
        self.assertIn('configuration path', reason or '')
        self.assertNotIn(KEY, reason or '')
        self.assertEqual(runner.calls, [])
        runner = FakeRunner()
        runner.login = ['ssh', '-i', 'C:/keys/' + KEY, 'sbxuser@sbx.example.invalid']      # a runner whose own login words hold the key
        reason = self.backend(sd, runner=runner).available()
        self.assertIn('ssh login', reason or '')
        self.assertNotIn(KEY, reason or '')
        self.assertEqual(runner.calls, [])
        named = self.tmp / ('ro-' + KEY + '.md')
        named.write_text('x', encoding='utf-8')
        (self.tmp / 'w2').mkdir()
        (self.tmp / 'w2' / ('f-' + KEY)).write_text('x', encoding='utf-8')
        for workdir, readonly in ((self.work, {'r-' + KEY: self.rules}), (self.work, {'rules': named}), (self.tmp / 'w2', {}),
                                  (self.tmp / KEY, {})):
            runner = FakeRunner()
            b = self.backend(sd, runner=runner)
            with self.assertRaises(sd.SandboxDockerError) as caught:
                b.open(workdir, readonly)
            self.assertNotIn(KEY, str(caught.exception))
            self.assertIn('holds the Claude key', str(caught.exception))
            self.assertFalse([a for a, d in runner.calls if a[:2] == ['docker', 'cp'] or a[:3] == ['docker', 'volume', 'create']], workdir)
            self.assertFalse([a for a, d in runner.calls if KEY in ' '.join(a) or (d is not None and KEY.encode() in d)])
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w') as tar:
            for name in ('work/ok.txt', 'work/' + KEY + '.txt'):
                info = tarfile.TarInfo(name); info.size = 1; tar.addfile(info, io.BytesIO(b'x'))
        runner = FakeRunner(tar=buf.getvalue(), lines=[('env ' + KEY + '\n').encode()])
        b, session = self.opened(sd, runner=runner)
        self.assertEqual(list(session.launch(['claude'], {}, None).lines()), ['env <key>'])     # the lead's own output is scrubbed too
        with self.assertRaises(sd.SandboxDockerError) as caught:
            b.call(runner, ['echo', 'a' + KEY])
        self.assertNotIn(KEY, str(caught.exception))
        into = self.tmp / 'back'
        session.fetch(into)
        self.assertEqual(sorted(p.name for p in into.iterdir()), ['ok.txt'])
        self.assertFalse([r for r in self.records if KEY in r])

    def test_guard_two_word_options_root_group_and_dns(self):
        # the second guard refuses the two-word forms too (host network, other security options, host-path or extra mounts); a server user
        # whose group is root is refused; the lead's DNS forwards nowhere and every mount is a named volume
        sd = self.load()
        for options in (['--network', 'host'], ['--net', 'container:x'], ['--security-opt', 'seccomp=unconfined'], ['-v', '/:/host'],
                        ['-v', '/var/run/docker.sock:/s'], ['--mount', 'type=bind,src=/,dst=/h'], ['--security-opt=apparmor=unconfined']):
            with self.assertRaises(sd.SandboxDockerError, msg=options):
                sd.check_run(['docker', 'run', *options, LEAD_ID, 'true'], LEAD_ID)
        runner = FakeRunner({('id', '-g'): [(0, b'0\n', b'')]})
        self.assertIn('gid 0', self.backend(sd, runner=runner).available() or '')
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        lead = self.lead_run(runner)
        self.assertEqual(after(lead, '--dns'), ['127.0.0.1'])
        for argv in runner.argvs('docker', 'run') + runner.argvs('docker', 'create'):
            for mount in after(argv, '-v'): self.assertTrue(mount.startswith(session.prefix + '-'), mount)

    def test_build_script_writes_and_removes_nothing(self):
        # the server build script feeds each Dockerfile to `docker build -` on stdin: outside the Dockerfile texts it makes no folder or
        # file and removes nothing by path; proxy.py is inside the proxy Dockerfile, checked by its sha256
        import base64, hashlib, re
        sd = self.load()
        a = sd.assets
        script = a.build_script()
        outside = re.sub(r"<<'ONECREW_EOF'\n.*?\nONECREW_EOF\n", '<<HEREDOC\n', script, flags=re.S)
        self.assertEqual(outside.count('<<HEREDOC'), 2)
        for word in ('mktemp', 'rm ', 'trap', 'mkdir', 'cat >', '$dir', ' -f '):
            self.assertNotIn(word, outside)
        self.assertIn("build_one lead <<'ONECREW_EOF'\n" + a.LEAD_DOCKERFILE + 'ONECREW_EOF\n', script)
        self.assertIn("build_one proxy <<'ONECREW_EOF'\n" + a.PROXY_DOCKERFILE + 'ONECREW_EOF\n', script)
        self.assertIn('-q -)"', outside)
        self.assertNotIn('COPY', a.PROXY_DOCKERFILE)
        embedded = re.search(r"echo '([A-Za-z0-9+/=]+)' \| base64 -d", a.PROXY_DOCKERFILE).group(1)
        self.assertEqual(base64.b64decode(embedded).decode('utf-8'), a.PROXY_PY)
        self.assertIn(hashlib.sha256(a.PROXY_PY.encode('utf-8')).hexdigest(), a.PROXY_DOCKERFILE)

    def test_work_volume_writable_by_lead_uid(self):
        # after open the -work volume is writable by the lead uid: a plain local volume (no driver options: a tmpfs one is emptied when
        # the never-started -files container unmounts it after docker cp), first mounted at /work by the -files create of the lead image,
        # whose /work is made as root and owned by the build UID:GID before USER (docker copies that owner onto the empty volume); the
        # build ids are the server user's (id -u / id -g), the same as every --user; open ends by probing `test -w /work` in the lead
        import re
        sd = self.load()
        a = sd.assets
        runner = FakeRunner()
        b, session = self.opened(sd, runner=runner)
        user = '1500:1500'
        work = f'{session.volume_work}:{sd.WORK_MOUNT}'
        self.assertEqual(runner.argvs('docker', 'volume', 'create', '--label', session.label, session.volume_work),
                         [['docker', 'volume', 'create', '--label', session.label, session.volume_work]])
        self.assertFalse([w for v in runner.argvs('docker', 'volume', 'create') for w in v if w in ('--driver', '-d', '--opt', '-o')])
        order = [argv for argv, _ in runner.calls]
        mounting = [i for i, argv in enumerate(order) if argv[:2] in (['docker', 'create'], ['docker', 'run']) and work in after(argv, '-v')]
        first = order[mounting[0]]
        self.assertEqual(first[:2], ['docker', 'create'])
        self.assertIn(session.files, after(first, '--name'))
        self.assertIn(LEAD_ID, first)
        self.assertEqual(after(first, '--user'), [user])
        self.assertFalse([w for w in first if 'nocopy' in w or 'tmpfs' in w])
        copy_in = order.index(['docker', 'cp', '-a', '-', f'{session.files}:{sd.WORK_MOUNT}'])
        self.assertLess(mounting[0], copy_in)
        lead = self.lead_run(runner)
        self.assertIn(work, after(lead, '-v'))
        self.assertEqual(after(lead, '--user'), [user])
        self.assertEqual(order[-1], ['docker', 'exec', session.lead, 'test', '-w', sd.WORK_MOUNT])
        dockerfile = a.LEAD_DOCKERFILE
        layer = f'RUN mkdir -p {sd.WORK_MOUNT} && chown "${{UID}}:${{GID}}" {sd.WORK_MOUNT} && chmod 0755 {sd.WORK_MOUNT}\n'
        self.assertEqual(a.WORK_LAYER, layer)
        self.assertLess(dockerfile.index('ARG UID'), dockerfile.index(layer))
        self.assertLess(dockerfile.index(layer), dockerfile.index('USER ${UID}:${GID}'))
        self.assertNotIn(layer, a.PROXY_DOCKERFILE)
        self.assertTrue(re.search(r'--build-arg UID="\$\(id -u\)" --build-arg GID="\$\(id -g\)"', a.build_script()))
        # a lead image whose /work the lead cannot write: open refuses before any key is sent, and the run's objects are removed
        runner = FakeRunner(answers={('docker', 'exec'): [(1, b'', b'')]})
        b = self.backend(sd, runner=runner)
        with self.assertRaises(sd.SandboxDockerError) as caught:
            b.open(self.work, {'rules': self.rules})
        self.assertIn(f'cannot write {sd.WORK_MOUNT}', str(caught.exception))
        self.assertFalse([d for _, d in runner.calls if d and KEY.encode() in d])
        self.assertEqual(runner.removed, {'containers', 'networks', 'volumes'})


if __name__ == '__main__':
    unittest.main()
