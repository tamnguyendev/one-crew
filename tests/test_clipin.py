"""CLIPIN: OneCrew accepts the installed CLIs (codex-cli 0.171.0, 2.1.331 (Claude Code), kiro-cli 3.5.0) and only those new strings, each with
real protocol evidence recorded in docs/. Every provider call here is faked; the evidence files are only read.

Rule of these cases (checker kiem-clipin.py): a case of new behaviour fails BY ASSERTION on the base 2.5.0.dev35, so a case that reads a new
file asserts that it exists first.
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from onecrew import providers

ROOT = Path(__file__).resolve().parents[1]
NEW = {'codex': ('codex-cli 0.171.0', 'docs/codex-cli-0.171.0-evidence.json', '0.171.0'),
       'claude': ('2.1.331 (Claude Code)', 'docs/claude-2.1.331-evidence.json', '2.1.331'),
       'kiro': ('kiro-cli 3.5.0', 'docs/kiro-cli-3.5.0-evidence.json', '3.5.0')}
OLD = {'codex': ('codex-cli 0.160.0',), 'claude': ('2.1.286 (Claude Code)',),
       'kiro': ('kiro-cli-chat 2.28.0', 'kiro-cli-chat 2.29.0', 'kiro-cli-chat 2.30.0')}
SECRET_KEY = re.compile(r'token|secret|passw|api_?key|authorization|cookie|credential|e-?mail|identity|account', re.I)
SECRET_VALUE = re.compile(r'sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{10,}|github_pat_|xox[bp]-|eyJ[A-Za-z0-9_-]{10,}\.|Bearer\s+\S{10,}|'
                          r'[\w.+-]+@[\w-]+\.[\w.-]+|AKIA[0-9A-Z]{16}')


def probe(provider, version, logged_in=True):
    """providers.doctor with the CLI faked: it prints `version`, and its login is the subscription one (or not)."""
    if provider == 'codex':
        auth = SimpleNamespace(returncode=0, stdout=b'', stderr=b'Logged in using ChatGPT' if logged_in else b'Logged in using an API key')
    elif provider == 'claude':
        auth = SimpleNamespace(returncode=0, stderr=b'', stdout=json.dumps({'loggedIn': True, 'authMethod': 'claude.ai' if logged_in else 'api_key'}).encode())
    else:
        auth = SimpleNamespace(returncode=0 if logged_in else 1, stdout=b'', stderr=b'')
    with patch('onecrew.providers.executable', return_value='native.exe'), \
            patch('onecrew.providers.subprocess.check_output', return_value=version.encode()), \
            patch('onecrew.providers.subprocess.run', return_value=auth):
        return providers.doctor(provider)


def walk(value):
    """(keys, string values) of a JSON value, at any depth."""
    keys, texts = [], []
    if isinstance(value, dict):
        for key, item in value.items():
            keys.append(key)
            more = walk(item)
            keys += more[0]; texts += more[1]
    elif isinstance(value, list):
        for item in value:
            more = walk(item)
            keys += more[0]; texts += more[1]
    elif isinstance(value, str):
        texts.append(value)
    return keys, texts


class TestClipin(unittest.TestCase):
    def assert_accepted(self, provider, version):
        result = probe(provider, version)
        self.assertEqual(result['available'], os.name == 'nt', result)
        self.assertEqual(result['live_verified'], os.name == 'nt', result)

    def assert_refused(self, provider, version, logged_in=True):
        result = probe(provider, version, logged_in)
        self.assertFalse(result['available'], (provider, version, result))
        self.assertTrue(result.get('reason'), result)

    def evidence(self, provider):
        path = ROOT / NEW[provider][1]
        self.assertTrue(path.is_file(), f'no evidence file {NEW[provider][1]}')
        return json.loads(path.read_text(encoding='utf-8'))

    # ---- the new versions -----------------------------------------------------------------------------------------------------------
    def test_codex_0_171_0_is_available(self):
        self.assert_accepted('codex', NEW['codex'][0])

    def test_claude_2_1_331_is_available(self):
        self.assert_accepted('claude', NEW['claude'][0])

    def test_kiro_cli_3_5_0_is_available(self):
        self.assert_accepted('kiro', NEW['kiro'][0])

    def test_each_new_version_has_exactly_one_evidence_file(self):
        for provider, (_, name, number) in NEW.items():
            with self.subTest(provider=provider):
                self.assertTrue((ROOT / name).is_file(), f'no evidence file {name}')
                self.assertEqual([p.name for p in (ROOT / 'docs').glob('*evidence*.json') if number in p.name], [Path(name).name])

    def test_evidence_files_record_the_accepted_version_and_a_passed_probe(self):
        for provider, (version, _, _) in NEW.items():
            with self.subTest(provider=provider):
                found = self.evidence(provider)
                self.assertEqual(found['version'], version)
                self.assertIs(found['verified'], True)
                self.assertIs(found['static_ok'], True)
                self.assertIs(found['live']['value_ok'], True)
                self.assertEqual(found['live']['model_calls'], 1)

    def test_evidence_has_no_secret_or_worktree_path(self):
        for provider in NEW:
            with self.subTest(provider=provider):
                keys, texts = walk(self.evidence(provider))
                self.assertEqual([k for k in keys if SECRET_KEY.search(k)], [])
                self.assertEqual([t for t in texts if SECRET_VALUE.search(t)], [])
                self.assertEqual([t for t in texts if 'wf-clipin' in t.casefold()], [])

    def test_every_accepted_string_in_the_pin_table_has_evidence(self):
        for provider, (version, _, _) in NEW.items():
            with self.subTest(provider=provider):
                self.assertEqual(self.evidence(provider)['version'], version)
                for accepted in (*OLD[provider], version):
                    self.assert_accepted(provider, accepted)

    def test_probe_script_exists_and_parses(self):
        script = ROOT / 'scripts' / 'verify_provider_cli.py'
        self.assertTrue(script.is_file(), 'no probe script for codex and claude')
        tree = ast.parse(script.read_text(encoding='utf-8'))
        self.assertIn('main', [n.name for n in tree.body if isinstance(n, ast.FunctionDef)])

    def load_script(self, name):
        spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        return script

    def test_a_failed_probe_prints_and_keeps_nothing_the_cli_said(self):
        secret = 'user@example.com-SECRET-9137'
        script = self.load_script('verify_provider_cli')
        logins = {'codex': (0, 'Logged in using ChatGPT', ''), 'claude': (0, json.dumps({'loggedIn': True, 'authMethod': 'claude.ai'}), '')}
        for provider in ('codex', 'claude'):
            for failure in ('login', 'exit', 'timeout'):
                def fake(argv, **extra):
                    if argv[-1] == '--version': return 0, NEW[provider][0], ''
                    if 'status' in argv: return (1, secret, secret) if failure == 'login' else logins[provider]
                    if failure == 'timeout': raise subprocess.TimeoutExpired([*argv, secret], 180, output=secret.encode())
                    return 1, secret, secret

                with self.subTest(provider=provider, failure=failure), tempfile.TemporaryDirectory() as folder, \
                        patch.object(script.core, 'executable', return_value='native.exe'), \
                        patch.object(script.core.shutil, 'which', return_value='native.exe'), patch.object(script, 'run', fake):
                    output = Path(folder) / 'evidence.json'
                    with contextlib.redirect_stdout(io.StringIO()) as printed, contextlib.redirect_stderr(io.StringIO()) as errors:
                        code = script.main([provider, '--model', 'a-model', '--output', str(output)])
                    self.assertEqual(code, 1)
                    self.assertFalse(output.exists(), 'a failed probe wrote an evidence file')
                    self.assertNotIn(secret, printed.getvalue() + errors.getvalue())
                    said = json.loads(printed.getvalue())
                    self.assertIs(said['verified'], False)
                    self.assertTrue(said['reason'])

        kiro = self.load_script('verify_kiro_cli')

        def fake_run(argv, cwd=None, timeout=30):
            if '--help' in argv: return 0, ' '.join(kiro.FLAGS) + ' v2', ''
            if '--list-models' in argv: return 0, json.dumps({'models': [{'model_id': 'a-model'}]}), ''
            if '--no-interactive' in argv: return 1, secret + '\n', secret
            return 0, 'kiro-cli 3.5.0', ''

        with tempfile.TemporaryDirectory() as folder, patch.object(kiro, 'executable', return_value='native.exe'), \
                patch.object(kiro, 'run', fake_run):
            output = Path(folder) / 'evidence.json'
            with patch.object(sys, 'argv', ['verify_kiro_cli.py', '--model', 'a-model', '--output', str(output)]), \
                    contextlib.redirect_stdout(io.StringIO()) as printed:
                self.assertEqual(kiro.main(), 1)
            self.assertNotIn(secret, printed.getvalue() + output.read_text(encoding='utf-8'))

    def test_a_version_line_that_is_not_a_version_is_neither_recorded_nor_printed(self):
        secret = 'user@example.com-SECRET-9137'
        script = self.load_script('verify_provider_cli')
        logins = {'codex': (0, 'Logged in using ChatGPT', ''), 'claude': (0, json.dumps({'loggedIn': True, 'authMethod': 'claude.ai'}), '')}
        said_instead = {'codex': (f'codex-cli 0.171.0 {secret}', secret, NEW['claude'][0], 'codex-cli 0.171.0\n' + secret),
                        'claude': (f'2.1.331 (Claude Code) {secret}', secret, NEW['codex'][0], secret + '\n2.1.331 (Claude Code)')}
        for provider, lines in said_instead.items():
            for line in lines:
                calls = []

                def fake(argv, **extra):
                    calls.append(argv)
                    if argv[-1] == '--version': return 0, line, ''
                    return logins[provider]

                with self.subTest(provider=provider, line=line), tempfile.TemporaryDirectory() as folder, \
                        patch.object(script.core, 'executable', return_value='native.exe'), patch.object(script, 'run', fake):
                    output = Path(folder) / 'evidence.json'
                    with contextlib.redirect_stdout(io.StringIO()) as printed:
                        code = script.main([provider, '--model', 'a-model', '--output', str(output)])
                    self.assertEqual(code, 1)
                    self.assertFalse(output.exists())
                    self.assertIs(json.loads(printed.getvalue())['static_ok'], False)
                    for part in (secret, line):
                        self.assertNotIn(part, printed.getvalue())
                    self.assertEqual(len(calls), 2, 'no model call after a failed static check')

        kiro = self.load_script('verify_kiro_cli')
        for line in (f'kiro-cli 3.5.0 {secret}', secret, NEW['codex'][0]):
            asked = []

            def fake_run(argv, cwd=None, timeout=30):
                asked.append(argv)
                if '--help' in argv: return 0, ' '.join(kiro.FLAGS) + ' v2', ''
                if '--list-models' in argv: return 0, json.dumps({'models': [{'model_id': 'a-model'}]}), ''
                return 0, line if argv[-1] == '--version' else '', ''

            with self.subTest(provider='kiro', line=line), tempfile.TemporaryDirectory() as folder, \
                    patch.object(kiro, 'executable', return_value='native.exe'), patch.object(kiro, 'run', fake_run):
                output = Path(folder) / 'evidence.json'
                with patch.object(sys, 'argv', ['verify_kiro_cli.py', '--model', 'a-model', '--output', str(output)]), \
                        contextlib.redirect_stdout(io.StringIO()) as printed:
                    self.assertEqual(kiro.main(), 1)
                written = json.loads(output.read_text(encoding='utf-8'))
                self.assertEqual((written['version'], written['static_ok'], written['verified']), (None, False, False))
                self.assertNotIn(line, printed.getvalue() + output.read_text(encoding='utf-8'))
                self.assertFalse([a for a in asked if '--no-interactive' in a], 'no model call after a failed static check')

    def test_probe_script_runs_the_adapter_command_once_and_reads_it_with_the_adapter(self):
        script = self.load_script('verify_provider_cli')
        for provider in ('codex', 'claude'):
            wanted = {'ok': True, 'echo': f'onecrew-{provider}-check'}
            calls = []

            def fake(argv, **extra):
                calls.append((argv, extra))
                if provider == 'claude':
                    return 0, json.dumps({'type': 'result', 'is_error': False, 'subtype': 'success', 'structured_output': wanted,
                                          'usage': {'input_tokens': 7, 'output_tokens': 3}}), ''
                (Path(extra['cwd']) / 'result.json').write_text(json.dumps(wanted), encoding='utf-8')
                return 0, json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 7, 'output_tokens': 3}}) + '\n', ''

            with self.subTest(provider=provider), patch.object(script.core, 'executable', return_value='native.exe'), \
                    patch.object(script.core.shutil, 'which', return_value='native.exe'), patch.object(script, 'run', fake):
                live = script.live_check(provider, 'a-model')
                self.assertEqual(len(calls), 1, 'one model call')
                argv, extra = calls[0]
                self.assertEqual(argv[0], 'native.exe')
                self.assertIn('a-model', argv)
                self.assertIn(b'onecrew-', extra['input'])
                self.assertEqual((live['exit_code'], live['value_ok'], live['model_calls'], live['usage']),
                                 (0, True, 1, {'input': 7, 'output': 3}), live)
                self.assertEqual([k for k in walk(live)[0] if SECRET_KEY.search(k)], [])

    # ---- controls ---------------------------------------------------------------------------------------------------------------------
    def test_old_pinned_versions_still_accepted(self):
        for provider, versions in OLD.items():
            for version in versions:
                with self.subTest(version=version):
                    self.assert_accepted(provider, version)

    def test_unverified_neighbour_versions_still_refused(self):
        neighbours = {'codex': ('codex-cli 0.171.1', 'codex-cli 0.170.0', 'codex-cli 0.171.0-beta', 'codex-cli 0.171'),
                      'claude': ('2.1.332 (Claude Code)', '2.1.330 (Claude Code)', '2.1.332', '2.1.331', '2.1.331 (Claude Code) x'),
                      'kiro': ('kiro-cli 3.5.1', 'kiro-cli 3.5', 'kiro-cli-chat 3.5.0', 'kiro-cli 3.5.0 x')}
        for provider, versions in neighbours.items():
            for version in versions:
                with self.subTest(version=version):
                    self.assert_refused(provider, version)

    def test_new_versions_still_need_authentication(self):
        for provider, (version, _, _) in NEW.items():
            with self.subTest(provider=provider):
                result = probe(provider, version, logged_in=False)
                self.assertFalse(result['available'], result)

    def test_a_version_of_another_provider_is_not_accepted(self):
        for provider in NEW:
            for other, (version, _, _) in NEW.items():
                if other == provider: continue
                with self.subTest(provider=provider, version=version):
                    self.assert_refused(provider, version)

    def test_refusal_of_unverified_kiro_still_names_the_verify_script(self):
        result = probe('kiro', 'kiro-cli-chat 9.9.9')
        self.assertFalse(result['available'])
        self.assertIn('verify_kiro_cli', result['reason'])
