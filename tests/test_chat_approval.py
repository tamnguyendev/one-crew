"""BANDUYET: the owner approves a revision in the Claude chat (onecrew.v2.chat_approval and the hook).

Everything is temporary: the ledger, the project (a git repository), HOME, USERPROFILE, LOCALAPPDATA, APPDATA, CLAUDE_CONFIG_DIR when a case sets
it, and the session transcript, written here in the format Claude Code used on 2026-12-11. The AI session is made by patching
ownership.in_ai_session, so no case depends on the markers of the environment it runs in. No provider is called."""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import cli
from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import hook_cli, install, ownership, plan as plans
from tests.v2_fixture import milestone, option, plan_json

WORDS = 'Toi dong y ban nay'
SESSION = 'sess-chat-1'
ASK_RULES = ['Bash(*owner approve*)', 'PowerShell(*owner approve*)']
CHECK_MATCHER = 'Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell'
SCHEDULING = ('ScheduleWakeup', 'CronCreate', 'RemoteTrigger', 'mcp__scheduled-tasks__create_scheduled_task',
              'mcp__scheduled-tasks__update_scheduled_task')


def posix(path):
    text = str(path).replace('\\', '/')
    return '//' + text[0].lower() + '/' + text[3:] if re.match(r'[A-Za-z]:/', text) else '//' + text.lstrip('/')


CLOCK = dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)      # the one clock of these cases: the hook's and the verb's


def ago(minutes):
    return (CLOCK - dt.timedelta(minutes=minutes)).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


class ChatApproval(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home, self.root, self.state = self.base / 'home', self.base / 'project', self.base / 'state'
        self.claude = self.home / '.claude'
        self.claude.mkdir(parents=True)
        self.root.mkdir()
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        for name in ('CLAUDE_CONFIG_DIR', 'ONECREW_LANG'): os.environ.pop(name, None)
        os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), LOCALAPPDATA=str(self.base / 'local'), APPDATA=str(self.base / 'roaming'),
                          CLAUDE_PROJECT_DIR=str(self.root), CLAUDE_CODE_SESSION_ID=SESSION)
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.exe = self.base / 'bin' / 'onecrew.exe'
        self.exe.parent.mkdir(); self.exe.write_text('x')
        self.ai = True
        for target, name, value in ((ownership, 'in_ai_session', lambda: self.ai), (ownership, 'declared_ai_actor', lambda: False),
                                    (ownership, 'started_by_check', lambda: False),
                                    (install, 'installed_exe', lambda: self.exe),
                                    (hook_cli, 'now', lambda: CLOCK.isoformat(timespec='seconds'))):
            patcher = patch.object(target, name, value); patcher.start(); self.addCleanup(patcher.stop)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)
        self.ledger = Ledger(self.root, self.state)
        (self.root / '.onecrew').mkdir()
        (self.root / '.onecrew' / 'config.json').write_text(json.dumps({'state_root': str(self.state)}), encoding='utf-8')
        self.settings_path = self.root / '.claude' / 'settings.local.json'
        self.install_hooks()

    # ---- helpers --------------------------------------------------------------------------------------------------------------

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE).decode().strip()

    def install_hooks(self):
        """The settings `onecrew init` writes (written here without running init)."""
        data = install.merge_settings({}, hook_cli.portable_settings(self.exe, self.state))
        permissions = data['permissions']
        permissions['deny'] = [rule for rule in permissions['deny'] if rule not in ASK_RULES]
        permissions['ask'] = list(ASK_RULES)
        self.write_json(self.settings_path, data)

    def write_json(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')

    def edit_settings(self, change):
        data = json.loads(self.settings_path.read_text(encoding='utf-8'))
        change(data)
        self.write_json(self.settings_path, data)

    def propose(self, value=None, name='P1'):
        return plans.propose(self.ledger, name, value or plan_json(), 'claude')

    def events(self, name='P1'):
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
        return [(e['kind'], e['payload']) for e in self.ledger.events(task)]

    def glob(self):
        return ['--project', str(self.root), '--state-root', str(self.state)]

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(self.glob() + list(args))
        return code, out.getvalue()

    def owner_approve(self, words=WORDS, revision=1, *extra):
        return self.cli('owner', 'approve', 'P1', '--revision', str(revision), '--reference', words, *extra)

    def command(self, words=WORDS, revision=1, name='P1'):
        return (f'onecrew --project "{self.root.as_posix()}" --state-root "{self.state.as_posix()}" owner approve {name} '
                f'--revision {revision} --reference "{words}"')

    def hook(self, verb, tool, tool_input, call='toolu_1', cwd=None):
        event = json.dumps({'session_id': SESSION, 'tool_use_id': call, 'cwd': str(cwd or self.root), 'tool_name': tool, 'tool_input': tool_input})
        stdin = type('In', (), {'buffer': io.BytesIO(event.encode('utf-8'))})()
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = hook_cli.main(['hook', verb])
        return code, out.getvalue(), err.getvalue()

    def shell(self, command, tool='Bash', call='toolu_1', cwd=None):
        return self.hook('check', tool, {'command': command}, call, cwd)

    def written(self, remind=False):
        """The settings `onecrew init` writes into a file that holds nothing yet."""
        return install.merge_settings({}, hook_cli.portable_settings(self.exe, self.state, remind=remind))

    def pre_tool_use(self, tool, tool_input):
        """What Claude Code does with the installed settings: every PreToolUse entry whose matcher names the tool runs its handler."""
        code, err = 0, ''
        for entry in self.written()['hooks']['PreToolUse']:
            if not re.fullmatch(entry['matcher'], tool): continue
            for handler in entry['hooks']:
                got, _, text = self.hook(handler['args'][-1], tool, tool_input)
                code, err = max(code, got), err + text
        return code, err

    def records(self):
        return [json.loads(p.read_text(encoding='utf-8')) for p in (self.state / 'chat-approval').glob('*.json')]

    def asked(self, words=WORDS, revision=1, name='P1', session=SESSION, minutes=1):
        """An asked record as the hook writes it, for the cases that change one field."""
        time = (CLOCK - dt.timedelta(minutes=minutes)).isoformat(timespec='seconds')
        self.write_json(self.state / 'chat-approval' / f'r{len(self.records()) if (self.state / "chat-approval").is_dir() else 0}.json',
                        {'session_id': session, 'tool_use_id': 'toolu_x', 'plan': name, 'revision': revision,
                         'words_sha256': hashlib.sha256(words.encode('utf-8')).hexdigest(), 'time': time})

    def turn(self, content=WORDS, minutes=2, session=SESSION, folder='proj', **fields):
        """One user turn in the transcript of `session`; by default a turn the owner typed."""
        entry = dict({'type': 'user', 'timestamp': ago(minutes), 'sessionId': session, 'promptSource': 'sdk', 'turnOrigin': 'human',
                      'message': {'role': 'user', 'content': content}}, **fields)
        path = self.claude / 'projects' / folder / (session + '.jsonl')
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + '\n')

    def ready(self, words=WORDS, value=None):
        """A proposed plan, a typed turn and the record the hook writes when the command is asked."""
        self.propose(value)
        self.turn(words)
        self.shell(self.command(words))

    def assert_approved(self, code, out, words=WORDS):
        self.assertEqual(code, 0, out)
        approvals = [p for k, p in self.events() if k == 'plan.approved']
        self.assertEqual([(p['revision'], p['by'], p['reference']) for p in approvals], [(1, 'owner', words)])
        exported = json.loads((self.root / '.onecrew' / 'active-plan.json').read_text(encoding='utf-8'))
        self.assertEqual((exported['plan'], exported['status'], exported['mode']), ('P1', 'approved', 'enforce'))

    def assert_refused(self, cause, words=WORDS, revision=1, *extra):
        before = self.events()
        code, out = self.owner_approve(words, revision, *extra)
        self.assertEqual(code, 2, out)
        self.assertIn(cause, out)
        self.assertIn('refused', out)
        self.assertEqual(self.events(), before)

    def enforced_plan(self):
        """A plan approved and enforced from the owner's own terminal, so the hook judges with the exported rules."""
        self.propose()
        self.ai = False
        self.assertEqual(self.cli('owner', 'approve', 'P1', '--reference', 'owner terminal')[0], 0)
        self.assertEqual(self.cli('owner', 'enforce', 'P1')[0], 0)
        self.ai = True

    def scratch_plan(self, mode='enforce', bash_deny=()):
        """An active plan written by hand; its scratch is the whole ~/.claude folder (a session that may write Claude's memory)."""
        self.write_json(self.root / '.onecrew' / hook_cli.FILE, {
            'plan': 'p', 'revision': 1, 'plan_sha': 'x', 'status': 'approved', 'mode': mode, 'owned': ['a.txt'], 'non_goals': [],
            'bash_deny': list(bash_deny), 'protected': [], 'scratch': [str(self.claude)], 'title': 'chat test', 'output': ['x'],
            'budget': {'max_calls': 5, 'time': 30}, 'milestones': [{'id': 'M1', 'title': 'M1', 'state': 'pending', 'verifier': {'type': 'command'}}],
            'project': str(self.root), 'state_root': str(self.state), 'exported_at': '2026-12-08T00:00:00+00:00'})

    def assert_asks(self, result, words=WORDS):
        code, out, err = result
        self.assertEqual(code, 0, err)
        self.assertIn('"permissionDecision": "ask"', out)
        reason = json.loads(out)['hookSpecificOutput']['permissionDecisionReason']
        for part in ('P1', '1', words): self.assertIn(part, reason)

    # ---- the hook -------------------------------------------------------------------------------------------------------------

    def test_hook_asks_single_owner_approve(self):
        self.enforced_plan()
        self.assert_asks(self.shell(self.command()))
        self.assert_asks(self.shell(f'onecrew owner approve P1 --revision 1 --reference "{WORDS}" --human', call='toolu_2'))

    def test_hook_asks_powershell_owner_approve(self):
        self.enforced_plan()
        self.assert_asks(self.shell(self.command(), tool='PowerShell'))
        self.assert_asks(self.shell(f"& 'D:\\Tools\\onecrew.exe' owner approve P1 --revision 1 --reference '{WORDS}'", tool='PowerShell', call='toolu_2'))

    def test_hook_asks_without_plan(self):
        self.propose()
        self.assert_asks(self.shell(self.command()))

    def test_hook_asks_in_log_mode(self):
        self.propose()
        self.scratch_plan(mode='log', bash_deny=[r're:\bowner\s+approve\b'])
        self.assert_asks(self.shell(self.command()))

    def test_hook_writes_asked_record(self):
        self.propose()
        self.shell(self.command())
        self.shell(self.command())                 # the user hook sees the same call: still one record
        folder = self.state / 'chat-approval'
        self.assertEqual(len(list(folder.glob('*.json'))) if folder.is_dir() else 0, 1)
        record = self.records()[0]
        self.assertEqual((record['session_id'], record['tool_use_id'], record['plan'], record['revision'], record['words_sha256']),
                         (SESSION, 'toolu_1', 'P1', 1, hashlib.sha256(WORDS.encode('utf-8')).hexdigest()))
        self.assertEqual(dt.datetime.fromisoformat(record['time']), CLOCK)

    def test_no_ask_when_the_record_cannot_be_written(self):
        self.propose()
        self.shell(self.command(), call='toolu_9')                                            # the record is there: a second hook of the same call still asks
        self.assert_asks(self.shell(self.command(), call='toolu_9'))
        code, out, err = self.shell(f'onecrew owner approve P1 --revision 1 --reference "{WORDS}" --state-root "{self.base / "none"}"', call='toolu_8')
        self.assertNotIn('"ask"', out)                                                        # no state root, no record, no ask

    def other_forms(self):
        """The single command chained, substituted, inside an interpreter, or without one of its two options."""
        single = self.command()
        return (single + ' && echo done', 'echo start; ' + single, single + ' | cat', f'echo $({single})',
                'python -c "run(\'onecrew owner approve P1 --revision 1 --reference x\')"',
                f'onecrew owner approve P1 --reference "{WORDS}"', 'onecrew owner approve P1 --revision 1')

    def assert_blocked(self, commands):
        for command in commands:
            with self.subTest(command=command):
                code, out, _ = self.shell(command)
                self.assertEqual(code, 2, out)
                self.assertFalse((self.state / 'chat-approval').exists())

    def test_hook_refuses_chained_owner_approve(self):
        self.scratch_plan(bash_deny=[r're:\bowner\s+approve\b'])
        self.assert_blocked(self.other_forms()[:5])

    def test_hook_refuses_incomplete_owner_approve(self):
        self.scratch_plan(bash_deny=[r're:\bowner\s+approve\b'])
        self.assert_blocked(self.other_forms()[5:])

    def test_hook_other_owner_verbs_still_refused(self):
        self.scratch_plan(bash_deny=[r're:\bowner\s+(?:accept|enforce|record)\b', r're:\bplan\s+approve\b'])
        self.assert_blocked(('onecrew owner accept P1 --artifact-sha ' + 'a' * 40 + ' --reference x',
                             'onecrew owner record --plan P1 --milestone M1 --result pass', 'onecrew owner enforce P1 --mode log',
                             'onecrew plan approve P1 --by owner --reference x'))

    def test_exported_plan_refuses_every_other_form(self):
        self.enforced_plan()                       # its deny list does not name the verb: the hook's own rule does
        self.assert_blocked(self.other_forms() + ('onecrew owner --human approve P1 --revision 1 --reference x',))

    def test_permission_rules_owner_approve_ask(self):
        deny = hook_cli.deny_rules(self.state)
        self.assertEqual([rule for rule in deny if 'owner approve' in rule], [])
        for rule in ('Bash(*plan approve*)', 'PowerShell(*plan approve*)', 'Bash(*owner accept*)', 'PowerShell(*owner accept*)'):
            self.assertIn(rule, deny)
        for printed in (hook_cli.portable_settings(self.exe, self.state), hook_cli.settings(self.root, self.state, self.base)):
            self.assertEqual(printed['permissions'].get('ask'), ASK_RULES)
        merged = install.merge_settings({'permissions': {'deny': ['Bash(rm *)', *ASK_RULES], 'ask': ['Bash(make:*)']}},
                                        hook_cli.portable_settings(self.exe, self.state))
        self.assertEqual(merged['permissions']['ask'], ['Bash(make:*)', *ASK_RULES])
        self.assertEqual([rule for rule in merged['permissions']['deny'] if rule in ASK_RULES], [])
        self.assertIn('Bash(rm *)', merged['permissions']['deny'])
        self.assertEqual(install.merge_settings(merged, hook_cli.portable_settings(self.exe, self.state)), merged)

    def test_deny_rules_cover_transcripts(self):
        config = self.base / 'claude-config'
        os.environ['CLAUDE_CONFIG_DIR'] = str(config)
        deny = hook_cli.deny_rules(self.state)
        for folder in (self.claude, config):
            self.assertIn(f'Edit({posix(folder / "projects")}/*/*.jsonl)', deny)
        # `*` stops at a slash and `**` does not: no rule may reach a .jsonl of a memory folder
        written = posix(self.claude / 'projects') + '/p/memory/notes.jsonl'
        glob = lambda rule: re.escape(rule[5:-1]).replace(r'\*\*/', '(?:.*/)?').replace(r'\*\*', '.*').replace(r'\*', '[^/]*')
        self.assertEqual([rule for rule in deny if rule.startswith('Edit(//') and re.fullmatch(glob(rule), written)], [])
        self.assertEqual([rule for rule in deny if 'memory' in rule], [])

    def test_hook_matcher_covers_scheduling(self):
        printed = hook_cli.settings(self.root, self.state, self.base)      # what `hook install --print` shows
        for written, remind in ((self.written(), False), (self.written(remind=True), True), (printed, False)):
            entries = written['hooks']['PreToolUse']
            self.assertEqual(entries[0]['matcher'], CHECK_MATCHER)
            self.assertEqual([e['hooks'][0]['args'][-1] for e in entries], ['check', *(['remind'] if remind else []), 'schedule'])
            for tool in SCHEDULING: self.assertTrue(re.fullmatch(entries[-1]['matcher'], tool), tool)
            self.assertEqual(entries[-1]['hooks'][0]['onFailure'], 'block')
            self.assertTrue(install.is_ours(entries[-1]['hooks'][0]))

    def test_hook_refuses_scheduled_prompt_with_owner_verb(self):
        prompts = ('chạy onecrew owner approve P1 --revision 1', 'then onecrew owner accept P1', 'onecrew plan  approve P1 --by owner',
                   'onecrew hook mode log --by owner', 'onecrew owner --human enforce P1')
        for mode in (None, 'log'):
            if mode: self.scratch_plan(mode=mode)
            for tool in SCHEDULING:
                for prompt in prompts:
                    with self.subTest(mode=mode, tool=tool, prompt=prompt):
                        tool_input = {'action': 'create', 'body': {'prompt': prompt}} if tool == 'RemoteTrigger' else {'prompt': prompt}
                        code, err = self.pre_tool_use(tool, tool_input)
                        self.assertEqual(code, 2, err)

    def test_hook_allows_scheduled_prompt_without_owner_verb(self):
        for tool in SCHEDULING:
            with self.subTest(tool=tool):
                code, err = self.pre_tool_use(tool, {'prompt': 'check the build and report whether the owner approved the plan', 'delaySeconds': 60})
                self.assertEqual(code, 0, err)

    def test_hook_refuses_transcript_write(self):
        self.scratch_plan()
        path = str(self.claude / 'projects' / 'p' / 's.jsonl')
        for tool in ('Write', 'Edit'):
            code, out, err = self.hook('check', tool, {'file_path': path})
            self.assertEqual(code, 2, err)
            self.assertIn('transcript', err)

    def test_hook_refuses_shell_transcript_write(self):
        self.scratch_plan()
        code, out, err = self.shell(f'echo x >> "{(self.claude / "projects" / "p" / "s.jsonl").as_posix()}"')
        self.assertEqual(code, 2, err)
        self.assertIn('transcript', err)

    def test_memory_write_still_allowed(self):
        self.scratch_plan()
        for name in ('x.md', 'x.jsonl'):
            with self.subTest(name=name):
                code, out, err = self.hook('check', 'Write', {'file_path': str(self.claude / 'projects' / 'p' / 'memory' / name), 'content': 'x'})
                self.assertEqual(code, 0, err)

    def test_transcript_write_is_refused_without_an_enforce_plan(self):
        (self.root / '.onecrew' / hook_cli.FILE).unlink(missing_ok=True)
        transcript = self.claude / 'projects' / 'p' / 's.jsonl'
        memory = self.claude / 'projects' / 'p' / 'memory' / 'x.jsonl'
        for mode in (None, 'log'):
            if mode: self.scratch_plan(mode=mode)
            with self.subTest(mode=mode):
                for tool in ('Write', 'Edit'):
                    code, out, err = self.hook('check', tool, {'file_path': str(transcript)})
                    self.assertEqual(code, 2, err); self.assertIn('transcript', err)
                for tool in ('Bash', 'PowerShell'):
                    code, out, err = self.shell(f'echo x >> "{transcript.as_posix()}"', tool=tool)
                    self.assertEqual(code, 2, err); self.assertIn('transcript', err)
                self.assertEqual(self.hook('check', 'Write', {'file_path': str(memory), 'content': 'x'})[0], 0)
                self.assertEqual(self.shell(f'echo x >> "{memory.as_posix()}"')[0], 0)
                self.assertEqual(self.shell(f'cat "{transcript.as_posix()}" | wc -l')[0], 0)      # reading it stays free
                for tool, form in (('Bash', 'echo x >> "$HOME/.claude/projects/p/s.jsonl"'), ('Bash', 'echo x >> ~/.claude/projects/p/s.jsonl'),
                                   ('PowerShell', 'Add-Content -Path "$env:USERPROFILE\\.claude\\projects\\p\\s.jsonl" -Value x'),
                                   ('Bash', 'echo x >> "$CLAUDE_CONFIG_DIR/projects/p/s.jsonl"'),
                                   ('Bash', "echo x >> ~/.claude/projects/p/s.json''l"), ('Bash', 'echo x >> "$(echo ~/.claude/projects/p/s.jsonl)"'),
                                   ('Bash', 'P=~/.claude/projects/p; echo x >> $P/s.jsonl'),
                                   ('Bash', "echo x >> ~/.claude/proj''ects/p/s.jsonl"), ('Bash', 'echo x >> "$HOME/.claude/projects/p/memory/../s.jsonl"')):
                    code, out, err = self.shell(form, tool=tool)
                    self.assertEqual(code, 2, f'{form}: {err}')
                p = (self.claude / 'projects' / 'p').as_posix()
                for form in ('"$HOME/.claude/projects/p/memory/x.jsonl"', '/tmp/notes.jsonl', '"$HOME/out/x.log"','"$HOME/.claude/projects/p/memory/notes[1].jsonl"',
                             '"$HOME/.claude/projects/p/memory/"*.jsonl', f'{p}/memory/note*.jsonl'):
                    self.assertEqual(self.shell(f'echo x >> {form}')[0], 0, form)
                for form in ('"$HOME/notes.jsonl"', '"$HOME/.claude/projects/p/sub/memory/s.jsonl"', '"$HOME/.claude/projects/p/memory/$Y"',
                             '"$HOME/.claude/projects/p/memory/$Y/s.jsonl"', '"$X/projects/p/memory/s.jsonl"', f'{p}/note*.jsonl',
                             '''"$HOME/.claude/projects/p/mem'ory/s.jsonl"''', '"$HOME/.claude/projects/p/memory/s.jsonl"; HOME=~/.claude/projects/q',
                             f'/tmp/x[y]/../../{p}/s.jsonl', '/tmp/l/s.jsonl; ln -s ~/.claude/projects /tmp/l'):     # memory is the folder DIRECTLY under a project, nothing open after it
                    self.assertEqual(self.shell(f'echo x >> {form}')[0], 2, form)

    def test_a_relative_transcript_write_is_resolved_from_the_hook_cwd_or_a_cd(self):
        (self.root / '.onecrew' / hook_cli.FILE).unlink(missing_ok=True)
        inside = self.claude / 'projects' / 'p'
        (inside / 'memory').mkdir(parents=True, exist_ok=True)
        for mode in (None, 'log'):
            if mode: self.scratch_plan(mode=mode)
            with self.subTest(mode=mode):
                for tool in ('Bash', 'PowerShell'):
                    for form in ('echo x >> s.jsonl', 'echo x >> s.json?', 'echo x >> $F', 'F=s.jsonl; echo x >> "$F"'):
                        code, out, err = self.shell(form, tool=tool, cwd=inside)      # cwd inside projects, no `projects` in the command
                        self.assertEqual(code, 2, f'{tool} {form}: {err}')
                for form in ('s.[j][s][o][n][l]', 's.jso[n]l', 's.{jsonl,x}', 's.json\\l', "$'s.jsonl'", '*.@(jsonl)'):   # open whatever the ending
                    for cwd, prefix in ((inside, ''), (self.root, f'{inside.as_posix()}/')):
                        code, out, err = self.shell(f'echo x >> {prefix}{form}', cwd=cwd)
                        self.assertEqual(code, 2, f'{prefix}{form}: {err}')
                for form in ('cd ~/.claude/projects/p && echo x >> s.jsonl', f'cd "{inside.as_posix()}"; echo x >> ../p/s.jsonl',
                             f'cd "{(inside / "memory").as_posix()}" && echo x >> ../s.jsonl'):
                    code, out, err = self.shell(form, cwd=self.root)      # a cd inside the command
                    self.assertEqual(code, 2, f'{form}: {err}')
                # memory stays writable; so does anything that cannot be a transcript
                for form in ('echo x >> memory/x.jsonl', f'cd "{(inside / "memory").as_posix()}" && echo x >> x.jsonl', 'echo x >> out.txt', 'cat s.jsonl | wc -l',
                             "python3 - <<'EOF'\nopen(p, 'w')\nEOF"):     # an interpreter's computed path: the plan's own rule
                    code, out, err = self.shell(form, cwd=inside)
                    self.assertEqual(code, 0, f'{form}: {err}')
                self.assertEqual(self.shell('echo x >> note*.jsonl', cwd=inside / 'memory')[0], 0)    # a glob in memory matches inside it
                self.assertEqual(self.shell('echo x >> s.jsonl', cwd=self.root)[0], 0)    # an ordinary project: an ordinary file

    def test_the_asked_records_are_not_written_from_a_shell(self):
        self.scratch_plan()
        code, out, err = self.shell(f'echo x > "{(self.state / "chat-approval" / "r.json").as_posix()}"')
        self.assertEqual(code, 2, err)

    def test_a_cmd_shim_is_not_asked(self):
        self.assertIsNone(hook_cli.approve_command('onecrew.cmd owner approve P1 --revision 1 --reference x'))
        for words in ("'a&calc'", "'a|b'", "'a%PATH%'", "'a^b'", '"a<b"'):      # what cmd.exe would read from a bare onecrew that is a shim
            self.assertIsNone(hook_cli.approve_command(f'onecrew owner approve P1 --revision 1 --reference {words}', powershell=True), words)
        self.assertEqual(hook_cli.approve_command("onecrew owner approve P1 --revision 1 --reference 'dong y'", powershell=True)['words'], 'dong y')

    # ---- the verb -------------------------------------------------------------------------------------------------------------

    def test_chat_approve_records_owner_words(self):
        self.ready()
        code, out = self.owner_approve()
        self.assert_approved(code, out)
        self.assertIn('"report"', out)
        self.assertIn('hook mode: enforce', out)

    def test_chat_approve_human_output_shows_enforce_and_doctor(self):
        self.ready()
        code, out = self.owner_approve(WORDS, 1, '--human')
        self.assert_approved(code, out)
        self.assertIn('hook mode: enforce', out)
        self.assertIn('PASS ', out)

    def test_refused_without_asked_record(self):
        self.propose(); self.turn()
        self.assert_refused('asked')

    def test_refused_record_other_session(self):
        self.propose(); self.turn(); self.asked(session='sess-other')
        self.assert_refused('asked')

    def test_refused_record_other_plan_revision_or_words(self):
        self.propose(); self.turn()
        for fields in ({'name': 'P2'}, {'revision': 2}, {'words': WORDS + ' khac'}):
            with self.subTest(fields=fields):
                self.asked(**fields)
                self.assert_refused('asked')

    def test_refused_record_older_than_15_minutes(self):
        self.propose(); self.turn(); self.asked(minutes=16)
        self.assert_refused('asked')

    def test_refused_option_missing_or_two(self):
        choices = {'recommended': 'A', 'reason': 'cheapest', 'items': [option('A', evidence=('a.txt:1',)), option('B', evidence=('a.txt:1',))]}
        self.propose(plan_json(options=choices))
        for words in ('Toi dong y', 'Toi dong y, A hay B deu duoc'):
            with self.subTest(words=words):
                self.turn(words); self.asked(words)
                self.assert_refused('options A, B', words)
        self.turn('Toi dong y, chon B'); self.asked('Toi dong y, chon B')
        self.assert_refused('options A, B', 'Toi dong y, chon B', 1, '--choose', 'A')
        code, out = self.owner_approve('Toi dong y, chon B')
        self.assert_approved(code, out, 'Toi dong y, chon B')
        self.assertEqual([p['chosen'] for k, p in self.events() if k == 'plan.approved'], ['B'])

    def test_refused_open_unknown(self):
        value = plan_json()
        value['understanding']['unknowns'] = [{'id': 'U1', 'question': 'What about U1?', 'status': 'open', 'closed_by': None, 'evidence': None,
                                               'affected': ['O1'], 'required_by': 'approval'}]
        self.propose(value); self.turn(); self.asked()
        self.assert_refused('unknown U1 is open')

    def test_refused_revision_not_latest(self):
        self.propose()
        plans.amend(self.ledger, 'P1', plan_json(title='Sample, second'), 'a second revision', 'claude')
        self.turn(); self.asked()
        self.assert_refused('only the latest revision (2)')

    def test_refused_doctor_fail(self):
        self.propose(); self.turn(); self.asked()
        self.edit_settings(lambda data: data.pop('hooks'))
        self.assert_refused('doctor')

    def test_refused_env_inputs_sha_mismatch(self):
        checker = self.base / 'checker.py'
        checker.write_text('print("ok")\n', encoding='utf-8')
        value = plan_json(milestones=[milestone(title='Checker sha256 ' + 'f' * 64)])
        value['milestones'][0]['verifier']['config'] = {'argv': [sys.executable, str(checker)], 'env_inputs': [str(checker)]}
        self.propose(value); self.turn(); self.asked()
        self.assert_refused('env_inputs')

    def test_refused_tracked_file_changed(self):
        self.propose(); self.turn(); self.asked()
        (self.root / 'a.txt').write_text('two\n')
        self.assert_refused('tracked file')

    def test_refused_without_ask_rule(self):
        self.propose(); self.turn(); self.asked()
        self.edit_settings(lambda data: data['permissions'].pop('ask'))
        self.assert_refused('ask rule')

    def test_refused_with_allow_rule(self):
        self.propose(); self.turn(); self.asked()
        config = self.base / 'claude-config'
        places = (self.claude / 'settings.json', self.root / '.claude' / 'settings.json', self.settings_path, config / 'settings.json')
        original = self.settings_path.read_text(encoding='utf-8')
        for path in places:
            with self.subTest(path=path), patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(config)}):
                if path == self.settings_path: self.edit_settings(lambda data: data['permissions'].update(allow=['Bash(onecrew owner approve:*)']))
                else: self.write_json(path, {'permissions': {'allow': ['Bash(onecrew owner approve:*)']}})
                self.assert_refused('allow rule')
                self.assert_refused(path.name)
                if path == self.settings_path: self.settings_path.write_text(original, encoding='utf-8')
                else: path.unlink()

    def test_refused_with_allow_rule_with_options_between(self):
        self.propose(); self.turn(); self.asked()
        self.edit_settings(lambda data: data['permissions'].update(allow=['Bash(onecrew owner --human approve:*)']))
        self.assert_refused('allow rule')

    def test_exemption_does_not_leak(self):
        self.ready()
        code, out = self.owner_approve()
        self.assertEqual(code, 0, out)
        self.assertTrue(ownership.owner_refused())
        with ownership.chat_approval_exemption():          # it lifts the two steps of an approval and nothing else
            self.assertEqual([ownership.owner_refused(what) for what in ('Approving a plan', 'Changing the hook mode')], [False, False])
            for what in ('An owner verdict', 'Changing enforcement', 'recording a decision as the owner', 'support rollback'):
                with self.subTest(what=what), self.assertRaises(LedgerError):
                    ownership.refuse_in_ai_session(what)
        before = self.events()
        code, out = self.cli('owner', 'accept', 'P1', '--artifact-sha', 'a' * 40, '--reference', WORDS)
        self.assertEqual(code, 2, out)
        self.assertIn('refused', out)
        self.assertEqual(self.events(), before)

    def test_other_owner_verbs_refused_in_ai_session(self):
        self.enforced_plan()
        before = self.events()
        for argv in (['owner', 'accept', 'P1', '--artifact-sha', 'a' * 40, '--reference', 'x'], ['owner', 'enforce', 'P1', '--mode', 'log'],
                     ['owner', 'record', '--plan', 'P1', '--milestone', 'M1', '--result', 'pass', '--artifact-sha', 'a' * 40,
                      '--receipt-file', str(self.base / 'r.json'), '--reference', 'x'],
                     ['owner', 'batch-confirm', '--reference', 'x', '--page-sha', 'a' * 64]):
            with self.subTest(argv=argv):
                code, out = self.cli(*argv)
                self.assertEqual(code, 2, out)
                self.assertIn('refused', out)
        self.assertEqual(self.events(), before)

    def test_owner_terminal_approve_unchanged(self):
        self.propose()
        self.ai = False
        code, out = self.cli('owner', 'approve', 'P1', '--reference', WORDS)
        self.assertEqual(code, 0, out)
        self.assertEqual([(p['by'], p['reference']) for k, p in self.events() if k == 'plan.approved'], [('owner', WORDS)])
        self.assertFalse((self.state / 'chat-approval').exists())

    # ---- way A: the words are a turn the owner typed in this session ----------------------------------------------------------

    def refuse_turns(self, *turns):
        self.propose(); self.asked()
        for fields in turns: self.turn(**fields)
        self.assert_refused('transcript')

    def test_words_from_peer_turn_refused(self):
        self.refuse_turns({'promptSource': 'system', 'turnOrigin': 'peer', 'isMeta': True}, {'content': 'Mot loi khac'})

    def test_words_from_wakeup_turn_refused(self):
        self.refuse_turns({'promptSource': 'system', 'turnOrigin': None, 'isMeta': True, 'wakeupSource': 'schedule'},
                          {'wakeupSource': 'schedule'}, {'isMeta': True})

    def test_words_from_task_notification_refused(self):
        self.refuse_turns({'promptSource': 'system', 'turnOrigin': 'task_notification'}, {'turnOrigin': 'host_synthetic'},
                          {'content': [{'type': 'tool_result', 'content': WORDS}]})

    def test_words_older_than_15_minutes_refused(self):
        self.refuse_turns({'minutes': 16})

    def test_words_part_of_turn_refused(self):
        self.refuse_turns({'content': WORDS + '. Them mot cau nua.'})

    def test_system_reminder_prefix_ignored(self):
        self.propose()
        self.turn('<system-reminder>\r\nnote\r\n</system-reminder>\r\n<system-reminder>two</system-reminder>\n  ' + WORDS + '\n')
        self.shell(self.command())
        self.assert_approved(*self.owner_approve())

    def test_words_in_other_session_refused(self):
        self.propose(); self.asked()
        self.turn('Mot loi khac')
        self.turn(session='sess-other')
        self.turn(folder='other', session=SESSION, sessionId='sess-other')
        self.assert_refused('transcript')

    def test_no_transcript_refused(self):
        self.propose(); self.asked()
        self.assert_refused('transcript')

    # ---- beyond the required cases ---------------------------------------------------------------------------------------------

    def test_only_one_literal_command_is_asked(self):
        good = 'onecrew owner approve P1 --revision 2 --choose A --reference "dong y"'
        self.assertEqual(hook_cli.approve_command(good)['revision'], 2)
        self.assertEqual(hook_cli.approve_command('"D:/x y/onecrew.exe" owner approve P1 --revision 1 --reference ok')['words'], 'ok')
        for command in ('onecrew owner approve P1 --revision 1 --reference "$WORDS"', 'onecrew owner approve P1 --revision 1 --reference "`w`"',
                        'onecrew owner approve P1 --revision 1 --reference x > out.txt', 'onecrew owner approve P1 --revision 1 --reference x &',
                        'onecrew owner approve P1 --revision 1 --reference x\necho y', './onecrew owner approve P1 --revision 1 --reference x',
                        'python onecrew owner approve P1 --revision 1 --reference x', 'onecrew owner approve P1 P2 --revision 1 --reference x',
                        'onecrew owner approve P1 --revision 1 --reference x --tick S1', 'onecrew owner approve P1 --revision 1 --reference "a\\"; rm x; \\""'):
            with self.subTest(command=command):
                self.assertIsNone(hook_cli.approve_command(command))
        self.assertIsNone(hook_cli.approve_command('onecrew owner approve P1 --revision 1 --reference a,b', powershell=True))

    def approve_with_enforce_failing(self, main, cause):
        """The approval is written, then the switch to enforce fails: the command succeeds and warns, it never says refused."""
        self.ready()
        with patch.object(hook_cli, 'main', main):
            code, out = self.owner_approve()
        self.assertEqual(code, 0, out)
        result = json.loads(out)
        self.assertNotIn('error', result)
        self.assertIn('IS recorded', result['warning'])
        self.assertIn(cause, result['warning'])
        self.assertEqual([p['revision'] for k, p in self.events() if k == 'plan.approved'], [1])
        self.assertTrue(ownership.owner_refused())

    def test_a_refused_switch_to_enforce_is_a_warning(self):
        def refused(argv):
            print(json.dumps({'error': 'no export', 'type': 'LedgerError'}))
            return 2
        self.approve_with_enforce_failing(refused, 'no export')

    def test_a_crashing_switch_to_enforce_is_a_warning(self):
        def broken(argv):
            raise OSError('no disk')
        self.approve_with_enforce_failing(broken, 'no disk')

    def test_doctor_warns_while_the_ask_rule_is_missing_or_the_old_deny_stays(self):
        hook = lambda: next(level for level, name, _ in install.doctor_facts(self.root, self.state, claude=None) if name == install.t('doctor.hook'))
        self.assertEqual(hook(), 'PASS')
        for change in (lambda d: d['permissions'].pop('ask'), lambda d: d['permissions']['deny'].append(ASK_RULES[0])):
            self.install_hooks(); self.edit_settings(change)
            self.assertEqual(hook(), 'WARN')


if __name__ == '__main__':
    unittest.main()
