"""NGONNGU: the tracking pages are English by default; the language of a view is lang= of the address, then the cookie onecrew-lang, then
"lang" of the ledger's tracking.json; every page has the "English · Tiếng Việt" switch; `onecrew init` saves the language; the command line,
--json and the words of init/doctor do not change.

A case of new behaviour fails BY ASSERTION on the base: it asserts what is new before it uses a name only the new code has.
"""
import contextlib
import html
import inspect
import io
import json
import os
import re
import subprocess
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import install, tracking_cli, tracking_web
from tests import dev31_page_js as page_js
from tests.v2_fixture import Fixture

PAGES = ('/', '/overview', '/sessions', '/direction')
VI_WORDS = 'Công việc'
LOGGED_IN = lambda: ('ok', '/usr/bin/claude', '')


class TestNgonNgu(Fixture):
    # ---- helpers ---------------------------------------------------------------------------------------------------------------------
    def setUp(self):
        super().setUp()
        self.approved()
        self.state = Path(self.ledger.state_root)

    def settings(self, **value):
        (self.state / 'tracking.json').write_text(json.dumps(value), encoding='utf-8')

    def served(self):
        return page_js.Served(self.state)

    def ask(self, server, path, cookie=None, method='GET'):
        request = urllib.request.Request(server.url.rstrip('/') + path, method=method, data=b'' if method == 'POST' else None,
                                         headers={'Cookie': cookie} if cookie else {})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.status, response.read().decode('utf-8')
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode('utf-8')

    def body(self, server, path, cookie=None):
        status, text = self.ask(server, path, cookie)
        self.assertEqual(status, 200, path + ': ' + text[:300])
        return text

    def speaks(self, server, language, path, cookie=None):
        text = self.body(server, path, cookie)
        self.assertIn(f'<html lang="{language}"', text, path)
        return text

    def project(self):
        base = Path(self.temp.name)
        repo = base / 'other'
        (repo / '.git').mkdir(parents=True, exist_ok=True)
        exe = base / 'venv' / 'onecrew'
        exe.parent.mkdir(exist_ok=True)
        exe.write_text('#!/bin/sh\n')
        env = patch.dict(os.environ, {'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')})
        env.start()
        self.addCleanup(env.stop)
        return repo, base / 'init-state', exe

    def init(self, **kwargs):
        repo, state, exe = self.project()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = install.init(**dict(dict(project=repo, state_root=state, yes=True, exe=exe, claude=LOGGED_IN), **kwargs))
        self.assertEqual(code, 0, out.getvalue())
        return state / 'tracking.json', out.getvalue()

    def new_parameters(self):
        self.assertIn('lang', inspect.signature(install.init).parameters)
        self.assertIn('ask_lang', inspect.signature(install.init).parameters)

    def saved(self, path):
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}

    # ---- which language a view uses ----------------------------------------------------------------------------------------------------
    def test_default_page_is_english(self):
        with self.served() as server:
            self.assertIn('<h2>Work</h2>', self.speaks(server, 'en', '/'))
            self.assertIn('Overview', self.speaks(server, 'en', '/overview'))
            value = json.loads(self.body(server, '/api/overview'))
        words = json.dumps([task['situation'] for group in value['projects'] for task in group['tasks']], ensure_ascii=False)
        self.assertIn('stage', words)
        self.assertIsNone(re.search('[ăâđêôơưạảấầắếềệốồộớờợụủứừựịỉỵỷ]', words.lower()), words[:400])

    def test_saved_english_is_used_without_address(self):
        self.settings(lang='en')
        with self.served() as server:
            for path in PAGES:
                self.speaks(server, 'en', path)

    def test_saved_vietnamese_keeps_vietnamese_pages(self):
        self.settings(lang='vi')
        with self.served() as server:
            self.assertIn(f'<h2>{VI_WORDS}</h2>', self.speaks(server, 'vi', '/'))
            self.speaks(server, 'vi', '/overview')

    def test_cookie_overrides_saved_language(self):
        with self.served() as server:
            self.settings(lang='en')
            self.speaks(server, 'vi', '/overview', 'a=1; onecrew-lang=vi')
            self.speaks(server, 'vi', '/', 'onecrew-lang=vi')
            self.settings(lang='vi')
            self.speaks(server, 'en', '/overview', 'onecrew-lang=en')
            self.speaks(server, 'en', '/', 'onecrew-lang=en')

    def test_address_lang_overrides_cookie(self):
        with self.served() as server:
            for path in ('/', '/overview'):
                self.speaks(server, 'vi', path + '?lang=vi', 'onecrew-lang=en')
                self.speaks(server, 'en', path + '?lang=en', 'onecrew-lang=vi')

    def test_bad_values_fall_through_and_are_not_echoed(self):
        self.settings(lang='fr-zq')
        with self.served() as server:
            for path in PAGES:
                text = self.speaks(server, 'en', path + '?lang=EN', 'onecrew-lang=xxzq')
                for value in ('lang=EN', 'xxzq', 'fr-zq'):
                    self.assertNotIn(value, text, path)

    def test_port_file_with_only_lang_is_valid(self):
        self.settings(lang='vi')
        try:
            port = tracking_web.default_port(self.state)
        except LedgerError as error:
            self.fail(str(error))
        self.assertEqual(port, tracking_web.DEFAULT_PORT)
        self.settings(lang='vi', port=9701)
        self.assertEqual(tracking_web.default_port(self.state), 9701)
        self.settings(lang='vi', port='9701')
        self.assertRaises(LedgerError, tracking_web.default_port, self.state)
        (self.state / 'tracking.json').write_text('{}', encoding='utf-8')
        self.assertEqual(tracking_web.default_port(self.state), tracking_web.DEFAULT_PORT)

    # ---- the switch, no question-------------------------------------------------------------------------------------------------------
    def test_no_question_overlay(self):
        with self.served() as server:
            for path in PAGES:
                for language in ('vi', 'en'):
                    text = self.body(server, f'{path}?lang={language}')
                    for gone in ('data-lang-choice', 'id="lang-choice"', 'sessionStorage'):
                        self.assertNotIn(gone, text, path)

    def test_language_switch_on_every_page(self):
        with self.served() as server:
            for path in PAGES:
                for saved in ('vi', 'en'):
                    self.settings(lang=saved)
                    text = self.body(server, path + '?q=%22%3E%3Cb%3Ezq&lang=' + saved)
                    self.assertNotIn('<b>zq', text)
                    links = {name: html.unescape(url) for url, name in re.findall(r'<a href="([^"]*)"[^>]*>(English|Tiếng Việt)</a>', text)}
                    self.assertEqual(sorted(links), ['English', 'Tiếng Việt'], path)
                    for name, code in (('English', 'en'), ('Tiếng Việt', 'vi')):
                        url = urllib.parse.urlsplit(links[name])
                        self.assertEqual(url.path, path)
                        self.assertEqual(urllib.parse.parse_qsl(url.query), [('q', '"><b>zq'), ('lang', code)])

    def test_page_saves_language_in_cookie(self):
        with self.served() as server:
            pages = [self.body(server, path) for path in ('/', '/overview')]
        for text in pages:
            found = re.search(r'/\*lang-choice\*/.*?/\*/lang-choice\*/', text, re.S)
            self.assertTrue(found and 'document.cookie' in found.group(0), 'no cookie script')
            self.assertIsNotNone(page_js.node(), 'Node is needed to run the page script')
            for search, wrote in (('?lang=vi', ['vi']), ('?plan=P1&lang=en', ['en']), ('', []), ('?lang=EN', [])):
                stub = ("var wrote=[],location={search:%s,pathname:'/',hash:''};var document={addEventListener:function(){}};"
                        "Object.defineProperty(document,'cookie',{set:function(v){wrote.push(v)},get:function(){return ''}});"
                        % json.dumps(search))
                result = subprocess.run([page_js.node(), '-'], input=stub + found.group(0) + 'console.log(JSON.stringify(wrote));',
                                        text=True, encoding='utf-8', capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr[-2000:])
                self.assertEqual(json.loads(result.stdout.strip().splitlines()[-1]),
                                 [f'onecrew-lang={v}; Path=/; Max-Age=31536000; SameSite=Strict' for v in wrote], search)

    # ---- init ----------------------------------------------------------------------------------------------------------------------------
    def test_init_lang_option_saves_language(self):
        self.new_parameters()
        repo, state, exe = self.project()
        state.mkdir(parents=True)
        (state / 'tracking.json').write_text('{"port": 9701, "so": ["x"]}', encoding='utf-8')
        path, _ = self.init(lang='vi')
        self.assertEqual(self.saved(path), {'port': 9701, 'so': ['x'], 'lang': 'vi'})
        out = io.StringIO()
        with patch.object(install, 'installed_exe', return_value=exe), \
                patch.object(install.claude_cli, 'cli_argv', side_effect=LedgerError('no Claude CLI in the test')), \
                contextlib.redirect_stdout(out):
            install.main(['init', '--lang', 'en', '--yes', '--project', str(repo), '--state-root', str(state)])
        self.assertEqual(self.saved(path), {'port': 9701, 'so': ['x'], 'lang': 'en'}, out.getvalue())

    def test_init_asks_language_when_interactive(self):
        self.new_parameters()
        asked = []

        def answer(text):
            def ask(question):
                asked.append(question)
                return text
            return ask

        confirm = lambda question: 'y'
        path, _ = self.init(yes=False, ask=confirm, ask_lang=answer(''))
        self.assertNotIn('lang', self.saved(path))
        path, _ = self.init(yes=False, ask=confirm, ask_lang=answer('2'))
        self.assertEqual(self.saved(path).get('lang'), 'vi')
        for text in ('', 'fr'):
            path, _ = self.init(yes=False, ask=confirm, ask_lang=answer(text))
            self.assertEqual(self.saved(path).get('lang'), 'vi')
        path, _ = self.init(yes=False, ask=confirm, ask_lang=answer('1'))
        self.assertEqual(self.saved(path).get('lang'), 'en')
        self.assertEqual(len(asked), 5)

    def test_init_with_yes_asks_nothing_new(self):
        self.new_parameters()
        asked = []
        path, _ = self.init(ask_lang=lambda question: asked.append(question) or '2')
        self.assertEqual(asked, [])
        self.assertFalse(path.exists())
        path.write_text('{"lang": "vi"}', encoding='utf-8')
        self.init(ask_lang=lambda question: asked.append(question) or '1')
        self.assertEqual((asked, path.read_text(encoding='utf-8')), ([], '{"lang": "vi"}'))

    def test_init_keeps_unreadable_tracking_json(self):
        self.new_parameters()
        _, state, _ = self.project()
        state.mkdir(parents=True)
        (state / 'tracking.json').write_bytes(b'{not json')
        path, out = self.init(lang='vi')
        self.assertEqual(path.read_bytes(), b'{not json')
        self.assertIn('tracking.json', out)

    # ---- what does not change ------------------------------------------------------------------------------------------------------------
    def listed(self, *flags):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tracking_cli.main(['--project', str(self.root), '--state-root', str(self.state), 'track', 'list', *flags])
        # the time of the read and elapsed times differ between two runs
        return re.sub(r'\d+', '0', out.getvalue())

    def test_cli_and_json_stay_as_before(self):
        before = (self.listed(), self.listed('--json'))
        self.settings(lang='en')
        self.assertEqual((self.listed(), self.listed('--json')), before)
        self.assertIn('[', before[0])
        self.assertIn('TASK-', before[0])

    def test_server_still_read_only(self):
        with self.served() as server:
            status, text = self.ask(server, '/', method='POST')
        self.assertEqual(status, 405)
        self.assertIs(json.loads(text)['read_only'], True)

    def test_messages_language_unchanged(self):
        _, state, _ = self.project()
        state.mkdir(parents=True)
        (state / 'tracking.json').write_text('{"lang": "vi"}', encoding='utf-8')
        with patch.dict(os.environ, {'ONECREW_LANG': ''}):
            _, english = self.init()
        (state / 'tracking.json').write_text('{"lang": "en"}', encoding='utf-8')
        with patch.dict(os.environ, {'ONECREW_LANG': 'vi'}):
            _, vietnamese = self.init()
        self.assertIn('Done. State root:', english)
        self.assertIn('Xong. Sổ:', vietnamese)


if __name__ == '__main__':
    unittest.main()
