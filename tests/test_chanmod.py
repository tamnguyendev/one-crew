"""CHANMOD: an AI session must not write Claude's extension folders (~/.claude/dev-mods, ~/.claude/plugins) or the user's settings, and every
absolute deny rule OneCrew writes has the form Claude Code matches on Windows (`//c/Users/x`, not `//C:/Users/x`). Way MAY: `hook user install`
writes those rules into the user settings too, and `hook user uninstall` takes exactly them away.

Every file here is in a temp folder: HOME, USERPROFILE, LOCALAPPDATA and APPDATA point into it (CLAUDE_CONFIG_DIR too when a case sets it), so the
real profile is never read or written. No provider is called; the hook only reads the text of a call."""
import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import hook_cli, where


def posix(path):
    """The form Claude Code matches, written out here on its own (not through hook_cli): `C:\\x\\y` -> `//c/x/y`."""
    text = str(path).replace('\\', '/')
    return '//' + text[0].lower() + '/' + text[3:] if re.match(r'[A-Za-z]:/', text) else '//' + text.lstrip('/')


def ours(folder):
    """The four rules of one Claude folder: Edit of dev-mods/**, plugins/**, settings.json, settings.local.json."""
    return [f'Edit({posix(folder / "dev-mods")}/**)', f'Edit({posix(folder / "plugins")}/**)',
            f'Edit({posix(folder / "settings.json")})', f'Edit({posix(folder / "settings.local.json")})']


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base / 'home'
        self.claude = self.home / '.claude'
        self.claude.mkdir(parents=True)
        self.repo = self.base / 'project'; (self.repo / '.git').mkdir(parents=True)        # a directory called .git is all `git_root` looks for
        (self.repo / 'a.txt').write_text('x\n', encoding='utf-8')
        self.state = self.base / 'state'
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        for name in ('CLAUDE_CONFIG_DIR', 'CLAUDE_PROJECT_DIR', 'ONECREW_LANG'): os.environ.pop(name, None)
        os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), LOCALAPPDATA=str(self.base / 'local'), APPDATA=str(self.base / 'roaming'))

    def plan(self):
        """An approved plan in enforce mode whose scratch is the whole ~/.claude folder (a session that may write Claude's memory)."""
        doc = {'plan': 'p', 'revision': 1, 'plan_sha': 'x', 'status': 'approved', 'mode': 'enforce', 'owned': ['a.txt'], 'non_goals': [], 'bash_deny': [],
               'protected': [], 'scratch': [str(self.claude)], 'title': 'CHANMOD test', 'output': ['x'], 'budget': {'max_calls': 5, 'time': 30},
               'milestones': [{'id': 'M1', 'title': 'M1', 'state': 'pending', 'verifier': {'type': 'command'}}],
               'project': str(self.repo), 'state_root': str(self.state), 'exported_at': '2026-12-08T00:00:00+00:00'}
        path = self.repo / '.onecrew' / hook_cli.FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc), encoding='utf-8')

    def check(self, tool, target=None, command=None):
        tool_input = {'command': command} if command is not None else {'file_path': str(target)}
        event = json.dumps({'tool_name': tool, 'tool_input': tool_input, 'cwd': str(self.repo), 'session_id': 's'})
        stdin = type('In', (), {'buffer': io.BytesIO(event.encode('utf-8'))})()
        err = io.StringIO()
        with patch.dict(os.environ, {'CLAUDE_PROJECT_DIR': str(self.repo)}), patch.object(sys, 'stdin', stdin), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = hook_cli.check(argparse.Namespace(project=None, state_root=None, scope='project'))
        return code, err.getvalue()

    def refused(self, tool, target=None, command=None):
        code, err = self.check(tool, target, command)
        self.assertIn('is protected', err, f'{tool} {target or command}')        # first: only the new code names these folders as protected
        self.assertEqual(code, 2, err)

    def allowed(self, tool, target=None, command=None):
        code, err = self.check(tool, target, command)
        self.assertEqual(code, 0, f'{tool} {target or command}: {err}')


class ChanMod(Base):
    def test_deny_absolute_posix_form(self):
        # every absolute rule of deny_rules has the //c/... form (drive lower case, no colon); none contains //<letter>:/
        rules = hook_cli.deny_rules(self.state)
        self.assertEqual([r for r in rules if re.search(r'//[A-Za-z]:/', r)], [])
        for rule in (f'Edit({posix(self.state)}/**)', f'Edit({posix(where.registry_file())})', f'Edit({posix(where.observation_keys_file())})',
                     f'Read({posix(self.claude / "settings.json")})', f'Edit({posix(self.claude / "CLAUDE.md")})', f'Edit({posix(self.claude / "agents")}/**)'):
            self.assertIn(rule, rules)
        absolute = [r for r in rules if '(//' in r]
        self.assertTrue(absolute and all(re.match(r'(Edit|Read)\(//[a-z]/[^:]*\)$', r) for r in absolute), absolute)

    def test_deny_has_dev_mods_plugins(self):
        # Edit rules for <home>/.claude/dev-mods/** and <home>/.claude/plugins/** in that form
        rules = hook_cli.deny_rules(self.state)
        self.assertIn(f'Edit({posix(self.claude / "dev-mods")}/**)', rules)
        self.assertIn(f'Edit({posix(self.claude / "plugins")}/**)', rules)

    def test_deny_has_user_settings_edit(self):
        # Edit rules for <home>/.claude/settings.json and settings.local.json; reading the extension folders stays allowed
        rules = hook_cli.deny_rules(self.state)
        self.assertIn(f'Edit({posix(self.claude / "settings.json")})', rules)
        self.assertIn(f'Edit({posix(self.claude / "settings.local.json")})', rules)
        self.assertEqual([r for r in rules if r.startswith('Read(') and re.search(r'dev-mods|plugins', r)], [])

    def test_deny_follows_config_dir(self):
        # CLAUDE_CONFIG_DIR set: the same rules under that folder too, and the home ones stay
        conf = self.base / 'claude-config'
        os.environ['CLAUDE_CONFIG_DIR'] = str(conf)
        rules = hook_cli.deny_rules(self.state)
        for rule in ours(conf) + ours(self.claude):
            self.assertIn(rule, rules)

    def test_plan_blocks_write_tool_dev_mods(self):
        # approved plan (scratch = ~/.claude): Write into dev-mods -> exit 2, "protected"; Edit into plugins too
        self.plan()
        self.refused('Write', self.claude / 'dev-mods' / 'mine' / 'index.js')
        self.refused('Edit', self.claude / 'plugins' / 'cache' / 'm' / 'p' / 'hooks.json')

    def test_plan_blocks_shell_plugins(self):
        # approved plan: Bash cp / > into plugins -> exit 2, "protected"
        self.plan()
        plugins = self.claude.as_posix() + '/plugins'
        self.refused('Bash', command=f'cp a.txt "{plugins}/p/hooks.js"')
        self.refused('Bash', command=f'echo x > "{plugins}/installed_plugins.json"')
        self.refused('Bash', command='mkdir -p ~/.claude/plugins/p && cp a.txt ~/.claude/plugins/p/x.js')

    def test_relative_rules_unchanged(self):
        # relative rules (**/plans/**, .onecrew/..., git push, owner verbs) keep their text and their order
        expected = ['Edit(**/plans/**)', 'Edit(**/*.sqlite*)', 'Edit(.onecrew/active-plan.json)', 'Edit(.onecrew/violations.jsonl)', 'Edit(.onecrew/hook-state.json)',
                    'Edit(.onecrew/config.json)', 'Edit(.claude/settings*.json)',
                    'Bash(git push:*)', 'Bash(git * push*)', 'PowerShell(git push *)', 'PowerShell(git * push*)',
                    'Bash(*git.exe*push*)', 'PowerShell(*git.exe*push*)', 'Bash(*send-pack*)', 'PowerShell(*send-pack*)', 'Bash(*http-push*)', 'PowerShell(*http-push*)',
                    'Bash(*git.cmd*push*)', 'PowerShell(*git.cmd*push*)', 'Bash(*-c*alias.*push*)', 'PowerShell(*-c*alias.*push*)',
                    'Bash(*-c*alias.*send-pack*)', 'PowerShell(*-c*alias.*send-pack*)', 'Bash(*--config-env*)', 'PowerShell(*--config-env*)',
                    'Bash(git config * alias.*)', 'PowerShell(git config * alias.*)']
        for verb in hook_cli.OWNER_DENY:
            expected += ['Bash(*' + verb + '*)', 'PowerShell(*' + verb + '*)']
        expected += hook_cli.OBSERVATION_DENY_RULES
        self.assertEqual([r for r in hook_cli.deny_rules(self.state) if '(//' not in r], expected)

    def test_plan_allows_reading_plugins(self):
        # approved plan: Read, ls, cat of plugins and dev-mods -> 0
        self.plan()
        (self.claude / 'plugins' / 'p').mkdir(parents=True)
        (self.claude / 'plugins' / 'p' / 'plugin.json').write_text('{}', encoding='utf-8')
        self.allowed('Read', self.claude / 'plugins' / 'p' / 'plugin.json')
        self.allowed('Bash', command=f'ls "{self.claude.as_posix()}/plugins"')
        self.allowed('Bash', command=f'cat "{self.claude.as_posix()}/plugins/p/plugin.json"')
        self.allowed('Bash', command='ls ~/.claude/dev-mods')

    def test_plan_allows_other_claude_dirs(self):
        # approved plan: write <home>/.claude/projects/p/memory/x.md -> 0 (only dev-mods, plugins and the settings files are refused)
        self.plan()
        self.allowed('Write', self.claude / 'projects' / 'p' / 'memory' / 'x.md')
        self.allowed('Bash', command=f'echo x > "{self.claude.as_posix()}/projects/p/memory/y.md"')

    def test_no_plan_hook_judges_nothing(self):
        # no plan: the hook still returns 0 (Claude Code's deny rules cover this; M2 measures it)
        self.allowed('Write', self.claude / 'dev-mods' / 'mine' / 'index.js')
        self.allowed('Bash', command=f'cp a.txt "{self.claude.as_posix()}/plugins/p/x.js"')

    # ---- way MAY: hook user install / uninstall -------------------------------------------------------------------------------------------------

    def program(self):
        """A program that answers like onecrew does for `--version` and `hook check --scope user`."""
        folder = self.base / 'bin'; folder.mkdir()
        if os.name == 'nt':
            exe = folder / 'onecrew.cmd'
            exe.write_text('@exit /b 0\r\n', encoding='ascii')
        else:
            exe = folder / 'onecrew'
            exe.write_text('#!/bin/sh\nexit 0\n', encoding='ascii'); exe.chmod(0o755)
        return exe

    def user(self, verb, settings, exe=None):
        argv = ['hook', 'user', verb, '--settings-file', str(settings), *(['--program', str(exe)] if exe else [])]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return hook_cli.main(argv)

    def settings_file(self, seed):
        """A user settings file in a temp folder that is not the profile of this process (the profile is refused in an AI session)."""
        path = self.base / 'profile' / 'settings.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(seed, indent=1), encoding='utf-8')
        return path

    def deny(self, path):
        return json.loads(path.read_text(encoding='utf-8')).get('permissions', {}).get('deny', [])

    def test_user_install_adds_extension_rules(self):
        # hook user install (temp settings file): Edit rules for dev-mods/**, plugins/**, settings.json, settings.local.json and the Read rule, //c/ form
        path = self.settings_file({'permissions': {'deny': ['Bash(example)']}})
        self.assertEqual(self.user('install', path, self.program()), 0)
        deny = self.deny(path)
        for rule in ours(self.claude) + [f'Read({posix(path)})']:
            self.assertIn(rule, deny)
        self.assertEqual([r for r in deny if re.search(r'//[A-Za-z]:/', r)], [])
        self.assertIn('Bash(example)', deny)

    def test_user_uninstall_removes_extension_rules(self):
        # install then uninstall: none of those rules left; a rule the user had (one of the same rules included) stays
        had = f'Edit({posix(self.claude / "plugins")}/**)'
        seed = {'theme': 'dark', 'permissions': {'deny': ['Bash(example)', had]}}
        path = self.settings_file(seed)
        self.assertEqual(self.user('install', path, self.program()), 0)
        self.assertIn(f'Edit({posix(self.claude / "dev-mods")}/**)', self.deny(path))
        self.assertEqual(self.user('uninstall', path), 0)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), seed)

    # ---- more cases (not in the checker's list) -------------------------------------------------------------------------------------------------

    def test_plan_blocks_inline_python_into_dev_mods(self):
        # approved plan: python -c writing a literal path into dev-mods -> "protected"
        self.plan()
        target = self.claude.as_posix() + '/dev-mods/m/x.js'
        self.refused('Bash', command=f'python -c "open(\'{target}\', \'w\').write(\'x\')"')

    def test_plan_blocks_config_dir_extensions(self):
        # approved plan, CLAUDE_CONFIG_DIR set: its dev-mods and plugins are protected too
        conf = self.base / 'claude-config'
        os.environ['CLAUDE_CONFIG_DIR'] = str(conf)
        self.plan()
        self.refused('Write', conf / 'dev-mods' / 'x.js')
        self.refused('Write', conf / 'plugins' / 'x.json')

    def test_config_dir_is_made_absolute(self):
        # CLAUDE_CONFIG_DIR given as ~/cfg/../conf: the rules name <home>/conf, never a ~ or a ..
        os.environ['CLAUDE_CONFIG_DIR'] = '~/cfg/../conf'
        rules = hook_cli.deny_rules(self.state)
        for rule in ours(self.home / 'conf'):
            self.assertIn(rule, rules)
        self.assertEqual([r for r in rules if '~' in r or '..' in r], [])

    def test_rule_path_forms(self):
        # the form of one path: drive, UNC, verbatim prefixes, POSIX
        for raw, want in (('C:\\Users\\Nguyen Van A\\.claude', '//c/Users/Nguyen Van A/.claude'), ('d:/x/y', '//d/x/y'), ('D:\\', '//d/'),
                          ('\\\\server\\share\\dir', '//server/share/dir'), ('\\\\?\\C:\\x', '//c/x'), ('\\\\?\\UNC\\server\\share\\x', '//server/share/x'),
                          ('/home/u', '//home/u')):
            with self.subTest(raw=raw):
                self.assertEqual(hook_cli.rule_path(raw), want)

    def test_uninstall_undoes_an_older_install(self):
        # a record written by an earlier install (Read rule in the old //C:/ form) is still undone
        seed = {'permissions': {'deny': ['Bash(example)']}}
        path = self.settings_file(seed)
        self.assertEqual(self.user('install', path, self.program()), 0)
        old = 'Read(//' + str(path.resolve()).replace('\\', '/').lstrip('/') + ')'
        record = path.with_name(path.name + '.onecrew-observation-rules.json')
        data, owned = json.loads(path.read_text(encoding='utf-8')), json.loads(record.read_text(encoding='utf-8'))
        if old not in data['permissions']['deny']:
            data['permissions']['deny'].append(old); owned['added'].append(old)
        path.write_text(json.dumps(data), encoding='utf-8'); record.write_text(json.dumps(owned), encoding='utf-8')
        self.assertEqual(self.user('uninstall', path), 0)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), seed)


if __name__ == '__main__':
    unittest.main()
