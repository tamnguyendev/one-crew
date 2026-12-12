"""Contract LUUKHOA: the Claude key of the docker sandbox, stored once in Windows Credential Manager and reused (onecrew/v2/sandbox_key.py,
with its use in onecrew/v2/sandbox_docker.py and the `sandbox key` subcommand of onecrew/v2/sandbox_run.py).
Every case uses fakes (Credential Manager api, store, terminal, clock, the ssh runner of tests/test_sandbox_docker.py) but
test_windows_store_roundtrip, which writes a random OneCrew/test/<hex> entry with a fake value and deletes it in finally. No case reads or
writes the owner's entry, calls a provider, ssh or docker. Every key here starts with FAKE_KEY_PREFIX and is made up.
The modules are imported INSIDE each case and a missing module, name or parameter becomes self.fail, so on a tree without this contract
every new-behaviour case is red by assertion, not by an error."""
import contextlib
import importlib
import io
import json
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import test_sandbox_docker as sdt

KEY_MODULE = 'onecrew.v2.sandbox_key'
DOCKER_MODULE = 'onecrew.v2.sandbox_docker'
RUN_MODULE = 'onecrew.v2.sandbox_run'
FAKE_KEY_PREFIX = 'luukhoa-fake-key-'        # every key of these tests starts with it; the M1 checker looks for it in files after the run
T0 = 1_800_000_000.0
DAY = 86400


def fake_key():
    return FAKE_KEY_PREFIX + secrets.token_hex(16)


class FakeApi:
    """The Credential Manager calls of sandbox_key.CredentialStore, in memory."""

    def __init__(self):
        self.items, self.calls = {}, []

    def write(self, target, blob, comment):
        self.calls.append(('write', target))
        self.items[target] = (blob, comment)

    def read(self, target):
        self.calls.append(('read', target))
        return self.items.get(target)

    def delete(self, target):
        self.calls.append(('delete', target))
        return self.items.pop(target, None) is not None


class FakeStore:
    """A KeySource store: records every call; entry is a sandbox_key.Entry or None."""

    def __init__(self, sk, key=None, stored_at=T0, days=30, refused_at=None):
        self.sk, self.calls, self.target, self.written = sk, [], 'OneCrew/test/fake', []
        self.entry = sk.Entry(key, stored_at, days, refused_at) if key else None

    def read(self):
        self.calls.append('read')
        return self.entry

    def write(self, key, days, now):
        self.calls.append('write')
        self.written.append((key, days, now))
        self.entry = self.sk.Entry(key, now, days, None)

    def mark_refused(self, now, only=None):
        self.calls.append('mark_refused')
        if self.entry is None or (only is not None and self.sk.digest(self.entry.key()) != only): return False
        self.entry = self.sk.Entry(self.entry.key(), self.entry.stored_at, self.entry.days, now)
        return True

    def forget(self):
        self.calls.append('forget')
        found, self.entry = self.entry is not None, None
        return found


class Tty(io.StringIO):
    def __init__(self, text, tty=True):
        super().__init__(text)
        self.tty = tty

    def isatty(self): return self.tty


class SandboxKey(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        (Path(self.tmp.name) / 'a.txt').write_text('alpha', encoding='utf-8')

    def load(self, name=KEY_MODULE):
        try:
            return importlib.import_module(name)
        except ImportError as error:
            self.fail(f'{name} does not import: {type(error).__name__}: {error}')

    def need(self, module, *names):
        missing = [n for n in names if not hasattr(module, n)]
        if missing: self.fail(f'{module.__name__} has no {", ".join(missing)}')
        return [getattr(module, n) for n in names]

    def terminal(self, sk, lines, keys, tty=True):
        """A fake window: stdin answers `lines`, getpass gives `keys` in turn; seen records setup-token, each getpass and the screen clear."""
        out, seen = Tty(''), []
        Terminal, = self.need(sk, 'Terminal')
        t = Terminal(stdin=Tty(''.join(line + '\n' for line in lines), tty), out=out, getpass=lambda prompt: seen.append('getpass') or keys.pop(0),
                     run=lambda: seen.append('setup-token'), clear=lambda: seen.append('clear'), environ={})
        return t, out, seen

    def source(self, sk, store, asked=None, now=T0 + DAY, stored=True):
        """A KeySource on `store` whose ask records the old entry and gives a new fake key (stored for 7 days unless stored=False)."""
        KeySource, = self.need(sk, 'KeySource')
        calls = asked if asked is not None else []

        def ask(store_, old, now_):
            calls.append(old)
            key = fake_key()
            if stored: store_.write(key, 7, now_)
            return key, stored
        return KeySource(store=store, ask=ask, clock=lambda: now)

    def backend(self, sd, keys, environ=None, runner=None, config=None):
        try:
            return sd.DockerBackend(config=config or sdt.CONFIG, runner=runner or sdt.FakeRunner(),
                                    environ={} if environ is None else environ, log=lambda line: None, keys=keys)
        except TypeError as error:
            self.fail(f'DockerBackend takes no keys source: {error}')

    # ---- the store (D1) -------------------------------------------------------------------------------------------------------------
    @unittest.skipUnless(os.name == 'nt', 'Windows Credential Manager')
    def test_windows_store_roundtrip(self):
        sk = self.load()
        CredentialStore, = self.need(sk, 'CredentialStore')
        store = CredentialStore(target='OneCrew/test/' + secrets.token_hex(8))
        key = fake_key()
        try:
            self.assertIsNone(store.read())
            store.write(key, 30, T0)
            entry = store.read()
            self.assertEqual((entry.key(), entry.stored_at, entry.days, entry.refused_at), (key, T0, 30, None))
            self.assertNotIn(key, repr(entry))
            self.assertTrue(store.mark_refused(T0 + 5))
            self.assertEqual((store.read().key(), store.read().refused_at), (key, T0 + 5))
            self.assertTrue(store.forget())
            self.assertIsNone(store.read())
            self.assertFalse(store.forget())
        finally:
            store.forget()

    def test_store_comment_has_no_key(self):
        sk = self.load()
        CredentialStore, = self.need(sk, 'CredentialStore')
        api = FakeApi()
        store = CredentialStore(target='OneCrew/test/x', api=api)
        key = fake_key()
        store.write(key, 12, T0)
        blob, comment = api.items['OneCrew/test/x']
        self.assertEqual(blob, key)
        self.assertEqual(json.loads(comment), {'stored_at': T0, 'days': 12, 'refused_at': None})
        self.assertTrue(store.mark_refused(T0 + 1))
        blob, comment = api.items['OneCrew/test/x']
        self.assertEqual(blob, key)
        self.assertNotIn(key, comment)
        self.assertEqual(json.loads(comment), {'stored_at': T0, 'days': 12, 'refused_at': T0 + 1})

    def test_store_target_this_machine_only(self):
        sk = self.load()
        TARGET, CRED_PERSIST, CredentialStore = self.need(sk, 'TARGET', 'CRED_PERSIST', 'CredentialStore')
        self.assertEqual(TARGET, 'OneCrew/sandbox-claude-key')
        self.assertEqual(CRED_PERSIST, 2)
        self.assertEqual(CredentialStore(api=FakeApi()).target, TARGET)

    def test_usable_rules(self):
        sk = self.load()
        usable, Entry = self.need(sk, 'usable', 'Entry')
        k = fake_key()
        self.assertIsNone(usable(Entry(k, T0, 10, None), T0 + 9 * DAY))
        self.assertIsNotNone(usable(Entry(k, T0, 10, None), T0 + 10 * DAY))
        self.assertIsNotNone(usable(Entry(k, T0, 10, T0 + 1), T0 + 2))
        self.assertIsNotNone(usable(None, T0))
        for reason in (usable(Entry(k, T0, 10, None), T0 + 10 * DAY), usable(Entry(k, T0, 10, T0 + 1), T0 + 2)):
            self.assertNotIn(k, reason)

    def test_usable_refuses_a_damaged_comment(self):
        sk = self.load()
        usable, Entry = self.need(sk, 'usable', 'Entry')
        for days in (0, 366, True, '30', None):
            with self.subTest(days=days):
                self.assertIsNotNone(usable(Entry(fake_key(), T0, days, None), T0 + 1))
        self.assertIsNotNone(usable(Entry(fake_key(), None, 30, None), T0 + 1))
        CredentialStore, = self.need(sk, 'CredentialStore')
        api = FakeApi()
        api.items['OneCrew/test/x'] = (fake_key(), 'not json')
        self.assertIsNotNone(usable(CredentialStore(target='OneCrew/test/x', api=api).read(), T0))

    # ---- where the key comes from (D2) -----------------------------------------------------------------------------------------------
    def test_variable_first_store_untouched(self):
        sk = self.load()
        store, asked = FakeStore(sk, key=fake_key()), []
        key = fake_key()
        self.assertEqual(self.source(sk, store, asked).obtain({sk.TOKEN_VARIABLE: key}), (key, 'variable'))
        self.assertEqual((store.calls, asked), ([], []))

    def test_variable_taken_once_and_empty_refused(self):
        sk = self.load()
        Refused, = self.need(sk, 'Refused')
        stored, key = fake_key(), fake_key()
        store, asked = FakeStore(sk, key=stored), []
        source, environ = self.source(sk, store, asked), {sk.TOKEN_VARIABLE: key}
        self.assertEqual(source.obtain(environ), (key, 'variable'))
        self.assertNotIn(sk.TOKEN_VARIABLE, environ)          # taken out: a second obtain cannot use it again
        self.assertEqual(store.calls, [])
        self.assertEqual(source.obtain(environ), (stored, 'store'))
        store, asked = FakeStore(sk, key=stored), []
        environ = {sk.TOKEN_VARIABLE: ''}
        with self.assertRaises(Refused) as caught:              # set but empty: refused, never the stored key instead
            self.source(sk, store, asked).obtain(environ)
        self.assertEqual((store.calls, asked, environ), ([], [], {}))
        self.assertIn(sk.TOKEN_VARIABLE, str(caught.exception))

    def test_ai_session_refused_before_store(self):
        sk = self.load()
        Refused, = self.need(sk, 'Refused')
        for marker in sk.AI_SESSION_MARKERS:
            with self.subTest(marker=marker):
                store, asked = FakeStore(sk, key=fake_key()), []
                with self.assertRaises(Refused):
                    self.source(sk, store, asked).obtain({marker: '1', sk.TOKEN_VARIABLE: fake_key()})
                self.assertEqual((store.calls, asked), ([], []))

    def test_stored_key_reused_without_asking(self):
        sk = self.load()
        key = fake_key()
        store, asked = FakeStore(sk, key=key), []
        self.assertEqual(self.source(sk, store, asked).obtain({}), (key, 'store'))
        self.assertEqual(asked, [])
        self.assertNotIn('write', store.calls)

    def test_expired_key_asks_again(self):
        sk = self.load()
        old = fake_key()
        store, asked = FakeStore(sk, key=old, days=3), []
        key, source = self.source(sk, store, asked, now=T0 + 3 * DAY).obtain({})
        self.assertNotEqual(key, old)
        self.assertEqual((source, len(asked), asked[0].key()), ('asked', 1, old))

    def test_refused_key_asks_again(self):
        sk = self.load()
        store, asked = FakeStore(sk, key=fake_key(), refused_at=T0 + 1), []
        key, source = self.source(sk, store, asked).obtain({})
        self.assertEqual((source, len(asked)), ('asked', 1))

    def test_missing_key_asks_and_once_is_not_stored(self):
        sk = self.load()
        store, asked = FakeStore(sk), []
        key, source = self.source(sk, store, asked, stored=False).obtain({})
        self.assertEqual((source, asked, store.calls), ('once', [None], ['read']))

    # ---- asking (D3) -----------------------------------------------------------------------------------------------------------------
    def test_ask_refuses_without_terminal(self):
        sk = self.load()
        ask, Refused = self.need(sk, 'ask', 'Refused')
        store = FakeStore(sk)
        t, out, seen = self.terminal(sk, ['L', '30'], [fake_key()], tty=False)
        with self.assertRaises(Refused):
            ask(store, None, T0, t)
        self.assertEqual((seen, store.calls), ([], []))

    def test_ask_setup_token_hidden_input_then_clear(self):
        sk = self.load()
        ask, = self.need(sk, 'ask')
        store, key = FakeStore(sk), fake_key()
        t, out, seen = self.terminal(sk, ['L', '30'], [key])
        self.assertEqual(ask(store, None, T0, t), (key, True))
        self.assertEqual(seen, ['setup-token', 'getpass', 'clear'])
        quiet = sk.Terminal(stdin=Tty(''), out=Tty(''), run=lambda: None, clear=lambda: None, environ={})
        self.assertIs(quiet.getpass, sk._getpass.getpass)     # by default the key is read without echo (never called here)
        self.assertEqual(store.written, [(key, 30, T0)])
        self.assertNotIn(key, out.getvalue())

    def test_ask_once_stores_nothing(self):
        sk = self.load()
        ask, = self.need(sk, 'ask')
        store, key = FakeStore(sk), fake_key()
        t, out, seen = self.terminal(sk, ['m'], [key])
        self.assertEqual(ask(store, None, T0, t), (key, False))
        self.assertEqual(store.calls, [])
        self.assertNotIn(key, out.getvalue())

    def test_ask_no_default_five_wrong_answers(self):
        sk = self.load()
        ask, Refused = self.need(sk, 'ask', 'Refused')
        store = FakeStore(sk)
        t, out, seen = self.terminal(sk, ['', 'x', 'yes', '1', ' '], [fake_key()])
        with self.assertRaises(Refused):
            ask(store, None, T0, t)
        self.assertEqual(store.calls, [])

    def test_ask_days_from_1_to_365(self):
        sk = self.load()
        ask, Refused = self.need(sk, 'ask', 'Refused')
        store, key = FakeStore(sk), fake_key()
        t, out, seen = self.terminal(sk, ['L', '0', '366', 'abc', '', '365'], [key])
        self.assertEqual(ask(store, None, T0, t), (key, True))
        self.assertEqual(store.written, [(key, 365, T0)])
        store2 = FakeStore(sk)
        t, out, seen = self.terminal(sk, ['L', '0', '0', '0', '0', '0'], [fake_key()])
        with self.assertRaises(Refused):
            ask(store2, None, T0, t)
        self.assertEqual(store2.calls, [])

    def test_ask_key_shape_checked(self):
        sk = self.load()
        ask, Refused = self.need(sk, 'ask', 'Refused')
        key = fake_key()
        store = FakeStore(sk)
        t, out, seen = self.terminal(sk, ['L', '30'], ['two words here plus padding', 'short', key])
        self.assertEqual(ask(store, None, T0, t), (key, True))
        store2 = FakeStore(sk)
        bad = FAKE_KEY_PREFIX + 'with a space ' + secrets.token_hex(8)
        t, out, seen = self.terminal(sk, ['L', '30'], [bad] * 5)
        with self.assertRaises(Refused) as caught:
            ask(store2, None, T0, t)
        self.assertEqual(store2.calls, [])
        self.assertNotIn(bad, out.getvalue() + str(caught.exception))

    def test_ask_reminds_to_revoke_old_key(self):
        sk = self.load()
        ask, Entry = self.need(sk, 'ask', 'Entry')
        old = Entry(fake_key(), T0, 30, T0 + 1)
        t, out, seen = self.terminal(sk, ['L', '30'], [fake_key()])
        ask(FakeStore(sk), old, T0 + 2, t)
        self.assertIn('claude.ai', out.getvalue())
        self.assertNotIn(old.key(), out.getvalue())
        t, out, seen = self.terminal(sk, ['L', '30'], [fake_key()])
        ask(FakeStore(sk), None, T0 + 2, t)
        self.assertNotIn('claude.ai', out.getvalue())

    def test_ask_end_of_input_and_missing_cli_refused(self):
        sk = self.load()
        ask, Refused, Terminal = self.need(sk, 'ask', 'Refused', 'Terminal')
        store = FakeStore(sk)

        def eof(prompt): raise EOFError
        t = Terminal(stdin=Tty(''), out=Tty(''), getpass=eof, run=lambda: None, clear=lambda: None, environ={})
        with self.assertRaises(Refused):
            ask(store, None, T0, t)
        t = Terminal(stdin=Tty(''), out=Tty(''), getpass=lambda p: fake_key(), run=lambda: None, clear=lambda: None, environ={})
        with self.assertRaises(Refused):          # the L/M answer never comes
            ask(store, None, T0, t)
        t = Terminal(stdin=Tty(''), out=Tty(''), environ={})
        with mock.patch.object(sk, 'find_claude', lambda environ: ['onecrew-luukhoa-no-such-program']), \
                mock.patch.object(sk.subprocess, 'run', side_effect=FileNotFoundError('no such program')):
            with self.assertRaises(Refused):
                t.run()
        claude_cli = importlib.import_module('onecrew.v2.claude_cli')
        with mock.patch.object(claude_cli, 'cli_argv', side_effect=RuntimeError('not found')), \
                mock.patch.object(sk.subprocess, 'run', side_effect=AssertionError('nothing may start')):
            with self.assertRaises(Refused):
                t.run()
        self.assertEqual(store.calls, [])

    def test_screen_cleared_however_the_paste_ends(self):
        sk = self.load()
        ask, Refused, Terminal = self.need(sk, 'ask', 'Refused', 'Terminal')
        store = FakeStore(sk)
        t, out, seen = self.terminal(sk, ['L', '30'], ['bad'] * 5)          # five bad pastes after setup-token printed a key
        with self.assertRaises(Refused):
            ask(store, None, T0, t)
        self.assertEqual((seen[0], seen[-1], seen.count('clear')), ('setup-token', 'clear', 1))

        def eof(prompt): raise EOFError

        def interrupt(prompt): raise KeyboardInterrupt
        for getpass, error in ((eof, Refused), (interrupt, KeyboardInterrupt)):
            with self.subTest(getpass=getpass.__name__):
                seen = []
                t = Terminal(stdin=Tty(''), out=Tty(''), getpass=getpass, run=lambda: seen.append('setup-token'),
                             clear=lambda: seen.append('clear'), environ={})
                with self.assertRaises(error):
                    ask(store, None, T0, t)
                self.assertEqual(seen, ['setup-token', 'clear'])
        self.assertEqual(store.calls, [])

    def test_ask_refuses_a_redirected_output(self):
        sk = self.load()
        ask, Refused, Terminal = self.need(sk, 'ask', 'Refused', 'Terminal')
        store, seen = FakeStore(sk), []
        t = Terminal(stdin=Tty('L\n30\n'), out=io.StringIO(), getpass=lambda p: seen.append('getpass') or fake_key(),
                     run=lambda: seen.append('setup-token'), clear=lambda: None, environ={})
        with self.assertRaises(Refused):          # setup-token would print the key into the file or pipe
            ask(store, None, T0, t)
        self.assertEqual((seen, store.calls), ([], []))

    def test_ask_days_only_ascii_digits(self):
        sk = self.load()
        ask, = self.need(sk, 'ask')
        store, key = FakeStore(sk), fake_key()
        t, out, seen = self.terminal(sk, ['L', '²', '٣', '12'], [key])
        self.assertEqual(ask(store, None, T0, t), (key, True))
        self.assertEqual(store.written, [(key, 12, T0)])

    def test_children_never_get_the_variable(self):
        sk = self.load()
        Terminal, = self.need(sk, 'Terminal')
        t = Terminal(stdin=Tty(''), out=Tty(''), environ={sk.TOKEN_VARIABLE: fake_key(), 'PATH': 'x'})
        self.assertEqual(t.child_environ(), {'PATH': 'x'})
        started = []
        with mock.patch.object(sk, 'find_claude', lambda environ: ['onecrew-luukhoa-no-such-program']), \
                mock.patch.object(sk.subprocess, 'run', lambda argv, **kw: started.append(kw.get('env'))):
            t.run()
            t.clear()
        self.assertEqual(started, [{'PATH': 'x'}, {'PATH': 'x'}])

    def test_usable_refuses_a_date_in_the_future_or_not_finite(self):
        sk = self.load()
        usable, Entry = self.need(sk, 'usable', 'Entry')
        for stored_at in (T0 + 30 * DAY, float('nan'), float('inf'), True):
            with self.subTest(stored_at=stored_at):
                self.assertIsNotNone(usable(Entry(fake_key(), stored_at, 365, None), T0))

    # ---- the docker backend (D2, D4) ------------------------------------------------------------------------------------------------
    def test_backend_takes_stored_key(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        key = fake_key()
        store = FakeStore(sk, key=key)
        runner = sdt.FakeRunner(lines=[b'{"type":"result","api_error_status":null}\n'])
        b = self.backend(sd, self.source(sk, store), runner=runner)
        self.assertIsNone(b.available())
        session = b.open(sdt.Path(self.tmp.name), {})
        lead = session.launch(['claude', '-p', 'x'], {}, None)
        list(lead.lines())
        sent = [data for argv, data in runner.calls if data and key.encode() in data]
        self.assertEqual(len(sent), 1)
        self.assertFalse(any(key in ' '.join(map(str, argv)) for argv, _ in runner.calls))
        self.assertNotIn('mark_refused', store.calls)

    def test_backend_ai_session_never_reads_store(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        store = FakeStore(sk, key=fake_key())
        runner = sdt.FakeRunner()
        b = self.backend(sd, self.source(sk, store), environ={sd.AI_SESSION_MARKERS[0]: '1'}, runner=runner)
        self.assertIsNotNone(b.available())
        self.assertEqual((store.calls, runner.calls), ([], []))

    def test_backend_without_source_unchanged(self):
        sd = self.load(DOCKER_MODULE)
        runner = sdt.FakeRunner()
        b = sd.DockerBackend(config=sdt.CONFIG, runner=runner, environ={}, log=lambda line: None)
        self.assertIn(sd.TOKEN_VARIABLE, b.available() or '')
        self.assertEqual(runner.calls, [])

    def test_backend_asks_only_with_a_usable_configuration(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        store, asked, runner = FakeStore(sk), [], sdt.FakeRunner()
        b = self.backend(sd, self.source(sk, store, asked), runner=runner, config={'host': 'sbx.example.invalid'})
        self.assertIn('lacks', b.available() or '')
        self.assertEqual((store.calls, asked, runner.calls), ([], [], []))

    def test_backend_refused_source_is_a_reason(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        KeySource, Refused = self.need(sk, 'KeySource', 'Refused')

        def ask(store, old, now): raise Refused('not a terminal')
        runner = sdt.FakeRunner()
        b = self.backend(sd, KeySource(store=FakeStore(sk), ask=ask, clock=lambda: T0), runner=runner)
        self.assertIn('no Claude key', b.available() or '')
        self.assertEqual(runner.calls, [])

    def test_constants_match_the_backend(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        self.assertEqual((sk.TOKEN_VARIABLE, sk.AI_SESSION_MARKERS), (sd.TOKEN_VARIABLE, sd.AI_SESSION_MARKERS))

    def refused_run(self, sk, sd, status, from_store=True, stored=True, store=None):
        store = store or FakeStore(sk, key=fake_key() if stored else None)
        environ = {} if from_store else {sk.TOKEN_VARIABLE: fake_key()}
        line = json.dumps({'type': 'result', 'is_error': True, 'api_error_status': status}).encode() + b'\n'
        runner = sdt.FakeRunner(lines=[b'{"type":"system"}\n', line, line])
        b = self.backend(sd, self.source(sk, store, stored=stored), environ=environ, runner=runner)
        self.assertIsNone(b.available())
        lead = b.open(sdt.Path(self.tmp.name), {}).launch(['claude', '-p', 'x'], {}, None)
        list(lead.lines())
        return store

    def test_refused_401_403_marks_stored_key(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        for status in (401, 403):
            with self.subTest(status=status):
                store = self.refused_run(sk, sd, status)
                self.assertEqual(store.calls.count('mark_refused'), 1)
                self.assertIsNotNone(store.entry.refused_at)

    def test_refused_mark_only_for_stored_key(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        store = self.refused_run(sk, sd, 401, from_store=False)
        self.assertEqual(store.calls, [])
        for status in (None, 500, 429):
            with self.subTest(status=status):
                self.assertNotIn('mark_refused', self.refused_run(sk, sd, status).calls)

    def test_refused_never_marks_a_once_key_or_a_newer_key(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        self.assertNotIn('mark_refused', self.refused_run(sk, sd, 401, stored=False).calls)      # M: used once, nothing stored
        store = FakeStore(sk, key=fake_key())
        source = self.source(sk, store)
        source.obtain({})
        newer = fake_key()
        store.entry = sk.Entry(newer, T0, 30, None)       # the owner stored a new key while the lead ran
        self.assertFalse(source.mark_refused())
        self.assertIsNone(store.entry.refused_at)
        CredentialStore, = self.need(sk, 'CredentialStore')
        api = FakeApi()
        real = CredentialStore(target='OneCrew/test/x', api=api)
        real.write(newer, 30, T0)
        self.assertFalse(real.mark_refused(T0 + 1, only=sk.digest(fake_key())))      # checked against the key read for the write itself
        self.assertIsNone(real.read().refused_at)

    def test_asked_and_stored_key_refused_is_marked(self):
        sk, sd = self.load(), self.load(DOCKER_MODULE)
        store = self.refused_run(sk, sd, 403, store=FakeStore(sk))
        self.assertEqual(store.calls.count('mark_refused'), 1)
        self.assertIsNotNone(store.entry.refused_at)

    def test_result_line_reader_never_raises(self):
        sd = self.load(DOCKER_MODULE)
        refused_status, = self.need(sd, 'refused_status')
        self.assertIsNone(refused_status('{"a":' + '[' * 100000 + ' "api_error_status"'))
        self.assertIsNone(refused_status('{"type":"result","api_error_status":true}'))
        self.assertIsNone(refused_status('{"type":"assistant","api_error_status":401}'))
        self.assertEqual(refused_status('{"type":"result","api_error_status":401}'), 401)

    # ---- sandbox key show | new | forget (D5) ---------------------------------------------------------------------------------------
    def test_key_show_never_prints_key(self):
        sk = self.load()
        main, = self.need(sk, 'main')
        key, out = fake_key(), io.StringIO()
        store = FakeStore(sk, key=key)
        self.assertEqual(main(['show'], environ={}, store=store, clock=lambda: T0 + 1, out=out), 0)
        shown = json.loads(out.getvalue())
        self.assertEqual((shown['stored'], shown['days'], shown['stored_at']), (True, 30, T0))
        self.assertNotIn(key, out.getvalue())

    def test_key_forget_and_new(self):
        sk = self.load()
        main, = self.need(sk, 'main')
        store = FakeStore(sk, key=fake_key())
        self.assertEqual(main(['forget'], environ={}, store=store, clock=lambda: T0, out=io.StringIO()), 0)
        self.assertIsNone(store.entry)
        key = fake_key()
        t, out, seen = self.terminal(sk, ['L', '9'], [key])
        self.assertEqual(main(['new'], environ={}, store=store, terminal=t, clock=lambda: T0, out=io.StringIO()), 0)
        self.assertEqual(store.written, [(key, 9, T0)])

    def test_key_new_without_terminal_stores_nothing(self):
        sk = self.load()
        main, = self.need(sk, 'main')
        store, out = FakeStore(sk), io.StringIO()
        t, _, seen = self.terminal(sk, ['L', '9'], [fake_key()], tty=False)
        self.assertEqual(main(['new'], environ={}, store=store, terminal=t, clock=lambda: T0, out=out), 1)
        self.assertEqual((store.written, seen), ([], []))
        self.assertIn('refused', out.getvalue())
        self.assertEqual(main(['show', 'extra'], environ={}, store=store, clock=lambda: T0, out=io.StringIO()), 2)

    def test_key_cli_refused_in_ai_session(self):
        sk = self.load()
        main, = self.need(sk, 'main')
        store, out = FakeStore(sk, key=fake_key()), io.StringIO()
        self.assertEqual(main(['show'], environ={sk.AI_SESSION_MARKERS[0]: '1'}, store=store, clock=lambda: T0, out=out), 2)
        self.assertEqual(store.calls, [])
        self.assertIn('refused', out.getvalue())

    def test_cli_routes_key_subcommand(self):
        sk, sr = self.load(), self.load(RUN_MODULE)
        seen = []
        with mock.patch.object(sk, 'main', lambda argv, **kw: seen.append(list(argv)) or 0):
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    code = sr.main(['sandbox', 'key', 'show'])
                except SystemExit as stop:
                    self.fail(f'sandbox_run.main has no key subcommand (exit {stop.code})')
        self.assertEqual((code, seen), (0, [['show']]))

    def test_run_without_backend_still_refused(self):
        sr = self.load(RUN_MODULE)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(sr.main(['sandbox', 'run', 'P1']), 2)
        self.assertIn('sandbox_unavailable', err.getvalue())


if __name__ == '__main__':
    unittest.main()
