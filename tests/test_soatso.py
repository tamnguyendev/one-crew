"""SOATSO: every outside review and every talk with Kiro/Codex goes through `onecrew engine-role run` (so it lands in the ledger), and each review is
tied to the patch it read.

  nudge     the check hook, on a shell call that runs kiro-cli or codex itself, adds ONE additionalContext notice (exit 0, never a decision)
  merged    when the session's plan speaks too, owner text and notice are ONE JSON line
  once      project hook and user hook on the same call: one notice (the user hook speaks only for an attached project that has no hook of its own)
  reviewed  engine-role run in read mode records the sha256 of the raw diff bytes (host.reviewed), the full base sha, `soát <12>` in the label
  page      the tracking page shows `(patch <12> · soát <12> · kỹ năng <id> <12>)` in the displayed text of a reply
  skill     `skills propose-file`, the skill pin of a Kiro role (agent file, fs_read only), refusals (unapproved, revoked, stale, tampered)

Every Kiro/Codex here is the FAKE CLI of test_vaingoai (a script in a temporary folder); no network, temporary ledgers and repositories, no owner
verb is run for real (the skill approval is the in-process fixture of a temporary ledger). New modules and functions are imported INSIDE the cases,
so each case fails by assertion or runtime error, not at import, on a tree without the new code.
"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.test_gsdp_a_standing as _st      # module aliases: a TestCase imported by name would be collected a second time here
import tests.test_vaingoai as _tv

REPO = Path(__file__).resolve().parents[1]
AI_ENV = ('CLAUDE_CODE_CHILD_SESSION', 'CLAUDECODE', 'ONECREW_VERIFIER', 'ONECREW_ACTOR')
NOTICE = 'engine-role run'
CHANGE = _tv.CHANGE


def only_own(cls):
    """Keep the cases of this class only: a subclass of a fixture must not run the fixture's own cases again."""
    for base in cls.__mro__[1:]:
        for name in dir(base):
            if name.startswith('test_') and name not in vars(cls):
                setattr(cls, name, None)
    return cls


def isolated_env(root, **extra):
    env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_CONFIG_DIR'}
    env.update(LOCALAPPDATA=str(Path(root) / 'la'), APPDATA=str(Path(root) / 'roam'), PYTHONIOENCODING='utf-8', PYTHONUTF8='1',
               PYTHONPATH=os.pathsep.join([str(REPO), env.get('PYTHONPATH', '')]).rstrip(os.pathsep), **extra)
    return env


def blocking(line):
    try:
        obj = json.loads(line)
    except ValueError:
        return True
    inner = obj.get('hookSpecificOutput') if isinstance(obj.get('hookSpecificOutput'), dict) else {}
    return 'decision' in obj or obj.get('continue') is False or 'permissionDecision' in inner or 'decision' in inner


# ---- nudge / once: the hook as a subprocess on a temporary repository ---------------------------------------------------------------------
HOOK_MAIN = '''
import sys
sys.path.insert(0, sys.argv[1])
from onecrew.v2 import hook_cli
args = ['--project', sys.argv[2], 'hook', 'check'] + (['--scope', sys.argv[3]] if sys.argv[3] else [])
sys.exit(hook_cli.main(args))
'''


class TestSoatsoHook(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.number = 0

    def repo(self, name='repo', attached=False, project_hook=False):
        repo = self.tmp / name
        (repo / '.claude').mkdir(parents=True)
        subprocess.run(['git', '-C', str(repo), 'init', '-q'], capture_output=True, check=True)
        if attached:
            (repo / '.onecrew').mkdir()
        if project_hook:
            (repo / '.claude' / 'settings.local.json').write_text(json.dumps({'hooks': {'PreToolUse': [{'matcher': '*', 'hooks': [
                {'type': 'command', 'command': 'onecrew --project ' + repo.as_posix() + ' hook check'}]}]}}), encoding='utf-8')
        return repo

    def hook(self, repo, tool='Bash', command=None, scope=None, use_id=True):
        """(exit code, stdout lines, stderr) of `onecrew --project <repo> hook check [--scope s]` with the documented stdin JSON."""
        self.number += 1
        tool_input = {'command': command} if command is not None else {'file_path': str(repo / 'codex.md'), 'content': 'x'}
        event = {'session_id': 's-soatso', 'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': tool_input,
                 'cwd': str(repo)}
        if use_id: event['tool_use_id'] = f't{self.number}'
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', HOOK_MAIN, str(REPO), str(repo), scope or ''], input=json.dumps(event).encode('utf-8'),
                              capture_output=True, cwd=str(self.tmp), timeout=180, env=isolated_env(self.tmp, CLAUDE_PROJECT_DIR=str(repo)))
        out = done.stdout.decode('utf-8', 'replace')
        return done.returncode, [x for x in out.splitlines() if x.strip()], done.stderr.decode('utf-8', 'replace')

    def notice(self, lines):
        try:
            return json.loads(lines[-1])['hookSpecificOutput']['additionalContext']
        except Exception:
            return ''

    def assert_nudged(self, repo, tool, command, scope=None):
        code, lines, err = self.hook(repo, tool, command, scope)
        ctx = self.notice(lines)
        self.assertEqual(code, 0, (command, err))
        self.assertEqual(len(lines), 1, (command, lines))
        self.assertIn(NOTICE, ctx, command)
        self.assertIn('plan advise', ctx, command)
        self.assertFalse(blocking(lines[-1]), (command, lines))

    def assert_quiet(self, repo, tool, command, scope=None):
        code, lines, err = self.hook(repo, tool, command, scope)
        self.assertEqual(code, 0, (command, err))
        self.assertNotIn(NOTICE, '\n'.join(lines), command)

    def test_nudge_kiro_and_codex_one_notice_exit_zero(self):
        repo = self.repo()
        for tool, command in (('Bash', "kiro-cli chat --no-interactive --model gpt-5.6-sol 'soát bản vá'"),
                              ('Bash', r"cd D:\x && C:\Tools\codex.exe exec --model gpt-5.6 'review'"),
                              ('PowerShell', "& 'C:\\Program Files\\Kiro\\kiro-cli.exe' chat --no-interactive hi"),
                              ('Bash', 'env KIRO_X=1 kiro-cli chat --no-interactive hi'),
                              ('Bash', 'codex.cmd exec --model gpt-5.6 hi'),
                              ('Bash', 'echo bat dau; codex exec --model gpt-5.6 hi'),
                              ('PowerShell', 'Write-Host a; kiro-cli chat --no-interactive hi')):
            with self.subTest(command=command):
                self.assert_nudged(repo, tool, command)

    def test_nudge_never_for_arguments_or_other_tools(self):
        repo = self.repo()
        self.assert_nudged(repo, 'Bash', 'codex exec --model gpt-5.6 hi')          # the control: the notice exists at all
        for tool, command in (('Bash', 'which codex'), ('Bash', 'npm i -g @openai/codex'), ('Bash', 'echo kiro-cli'),
                              ('Bash', 'onecrew engine-role run P1 --role soat --ask "soát" --base HEAD~1'),
                              ('Bash', 'git log --oneline --grep codex'), ('Write', None)):
            with self.subTest(command=command):
                self.assert_quiet(repo, tool, command)

    def test_nudge_dot_only_powershell_dot_source(self):
        repo = self.repo()
        self.assert_nudged(repo, 'PowerShell', '. codex exec --model gpt-5.6 hi')       # PowerShell dot-source runs codex
        self.assert_nudged(repo, 'PowerShell', '. kiro-cli chat --no-interactive hi')
        self.assert_quiet(repo, 'Bash', '. codex')                                      # Bash: the program is . and codex only its argument
        self.assert_quiet(repo, 'Bash', '. kiro-cli chat --no-interactive hi')

    def test_nudge_project_scope_always_user_scope_needs_attached_project(self):
        bare = self.repo('bare')
        attached = self.repo('attached', attached=True)
        self.assert_nudged(bare, 'Bash', 'codex exec hi', scope='project')           # project scope: always
        self.assert_nudged(attached, 'Bash', 'codex exec hi', scope='user')           # user scope: the project has .onecrew and no hook of its own
        self.assert_quiet(bare, 'Bash', 'codex exec hi', scope='user')

    def test_once_two_hooks_one_notice(self):
        repo = self.repo('both', attached=True, project_hook=True)
        project = self.hook(repo, 'Bash', 'kiro-cli chat --no-interactive hi', 'project', use_id=False)      # no call id: the user hook asks only whether the project has a hook of OneCrew's
        user = self.hook(repo, 'Bash', 'kiro-cli chat --no-interactive hi', 'user', use_id=False)
        self.assertEqual((project[0], user[0]), (0, 0), (project, user))
        self.assertEqual(('\n'.join(project[1]).count(NOTICE), '\n'.join(user[1]).count(NOTICE)), (1, 0), (project, user))
        self.assertFalse(blocking(project[1][-1]))

    def test_once_user_hook_speaks_when_project_has_no_hook(self):
        alone = self.repo('alone', attached=True)
        code, lines, err = self.hook(alone, 'Bash', 'kiro-cli chat --no-interactive hi', 'user')
        self.assertEqual((code, '\n'.join(lines).count(NOTICE)), (0, 1), (lines, err))
        bare = self.repo('bare')
        code, lines, err = self.hook(bare, 'Bash', 'kiro-cli chat --no-interactive hi', 'user')      # not attached to OneCrew: silent
        self.assertEqual((code, '\n'.join(lines).count(NOTICE)), (0, 0), (lines, err))


only_own(TestSoatsoHook)


# ---- merged: the session plan speaks too ---------------------------------------------------------------------------------------------
WRAP = """
import runpy, sys
from onecrew.v2 import owner_results
def fake(plan, root, event, output=None):
    if output: output('OWNER-MARK-5521')
owner_results.hook = fake
sys.argv = ['onecrew'] + sys.argv[1:]
runpy.run_module('onecrew', run_name='__main__')
"""


class TestSoatsoMerged(_st.StandingFixture):
    def setUp(self):
        super().setUp()
        self.plain(mode='log')

    def spoken(self, command):
        event = dict(self.tool('Bash', command=command))
        env = dict({k: v for k, v in os.environ.items() if k not in ('CLAUDE_CODE_CHILD_SESSION', 'CLAUDECODE')}, PYTHONUTF8='1',
                   PYTHONPATH=os.pathsep.join([str(REPO), os.environ.get('PYTHONPATH', '')]).rstrip(os.pathsep))
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', WRAP, '--project', str(self.root), '--state-root', str(self.state), 'hook', 'check'],
                              input=json.dumps(event).encode('utf-8'), capture_output=True, cwd=str(REPO), timeout=180, env=env)
        out = done.stdout.decode('utf-8', 'replace')
        lines = [x for x in out.splitlines() if x.strip()]
        try:
            ctx = json.loads(lines[0])['hookSpecificOutput']['additionalContext'] if len(lines) == 1 else None
        except Exception:
            ctx = None
        return done.returncode, lines, ctx, done.stderr.decode('utf-8', 'replace')

    def test_merged_single_json_owner_text_and_notice(self):
        code, lines, ctx, err = self.spoken('kiro-cli chat --no-interactive hi')
        self.assertEqual(code, 0, err)
        self.assertEqual(len(lines), 1, lines)
        self.assertIsNotNone(ctx, lines)
        self.assertIn('OWNER-MARK-5521', ctx)
        self.assertIn(NOTICE, ctx)
        self.assertFalse(blocking(lines[0]), lines)

    def test_merged_ordinary_command_keeps_owner_text_only(self):
        code, lines, ctx, err = self.spoken('codex exec hi')                    # the control: the merge exists on a direct engine call
        self.assertEqual((code, len(lines)), (0, 1), (lines, err))
        self.assertIn(NOTICE, ctx or '')
        code, lines, ctx, err = self.spoken('git status')
        self.assertEqual((code, len(lines)), (0, 1), (lines, err))
        self.assertIn('OWNER-MARK-5521', ctx or '')
        self.assertNotIn(NOTICE, ctx or '')


only_own(TestSoatsoMerged)


# ---- reviewed / page / skill: engine-role run with the fake CLI ---------------------------------------------------------------------------
AGENT_LOG = """
_agents = Path('.kiro') / 'agents'
with (here / 'agents.jsonl').open('a', encoding='utf-8') as _log:
    _log.write(json.dumps({'args': args, 'cwd': os.getcwd(), 'agents': {p.name: p.read_text(encoding='utf-8') for p in _agents.glob('*.json')} if _agents.is_dir() else {}}) + '\\n')
"""


def leaves(node, mark):
    """The smallest dicts of the page that hold `mark` (the {text, raw} wrappers are skipped), as JSON strings."""
    found = []

    def walk(x):
        if isinstance(x, dict):
            kids = [walk(v) for v in x.values()]
            if any(kids): return True
            if not set(x) - {'text', 'raw'}: return False
            if mark in json.dumps(x, ensure_ascii=False, default=str):
                found.append(json.dumps(x, ensure_ascii=False, default=str)); return True
            return False
        if isinstance(x, list):
            return any([walk(v) for v in x])
        return False
    walk(node)
    return found


def shown(entry):
    """What the page displays of one entry: its text, label and result strings (or {text})."""
    texts = []
    obj = json.loads(entry)
    for key in ('text', 'label', 'result'):
        x = obj.get(key)
        if isinstance(x, str): texts.append(x)
        elif isinstance(x, dict) and isinstance(x.get('text'), str): texts.append(x['text'])
    return ' '.join(texts)


def role_lines(text, roles):
    """role -> True when `text` has an `onecrew engine-role run <plan> --role <role> ... --ask` line (a reading role also names its diff source)."""
    import re
    res = {}
    for name, read in roles.items():
        hits = [l for l in text.splitlines() if re.search(r'onecrew engine-role run (?!-)\S+ --role ' + name + r'\b.*--ask', l)]
        res[name] = bool(hits) and (not read or any('--diff-file' in l or '--base' in l for l in hits))
    return res


class SoatsoEngine(_tv.TestVaiNgoai):
    def setUp(self):
        super().setUp()
        (self.fake / 'fake_cli.py').write_text(_tv.FAKE.replace("mode = (here / 'mode.txt')", AGENT_LOG + "mode = (here / 'mode.txt')"), encoding='utf-8')
        home = self.base / 'home'; home.mkdir()
        self.home = home
        env = mock.patch.dict(os.environ, {'HOME': str(home), 'USERPROFILE': str(home)})
        env.start(); self.addCleanup(env.stop)
        self.other = self.base / 'khac.diff'
        self.other.write_bytes(b'\xef\xbb\xbf--- a/b.txt\r\n+++ b/b.txt\r\n@@ -1 +1 @@\r\n-bee MARK-B-5150\r\n+bee OTHER-MARK-8181\r\n')

    def agent_calls(self):
        path = self.fake / 'agents.jsonl'
        return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

    def base_diff_sha(self, base):
        raw = subprocess.run(['git', '-C', str(self.root), 'diff', '--no-ext-diff', '--no-textconv', base, '--'], capture_output=True).stdout
        return hashlib.sha256(raw).hexdigest()

    # ---- reviewed ----
    def test_reviewed_file_sha_of_the_patch_and_label(self):
        self.approved()
        self.reply(_tv.fenced(CHANGE)); code, w = self.ask(name='coder')
        self.assertEqual((code, w.get('status')), (0, 'ok'), w)
        patch_file = w.get('patch_file')
        self.assertTrue(patch_file, w)
        sha = hashlib.sha256(Path(patch_file).read_bytes()).hexdigest()
        self.reply('Looks fine, nothing to change.')
        code, r = self.ask('--diff-file', patch_file, name='checker')
        self.assertEqual((code, r.get('status')), (0, 'ok'), r)
        ret = self.returned()[-1]
        self.assertEqual(ret['host'].get('reviewed'), sha)
        self.assertEqual(sha, w.get('patch'))
        self.assertIn('soát ' + sha[:12], ret.get('label') or '')

    def test_reviewed_bom_crlf_raw_bytes_of_the_file(self):
        self.approved()
        code, r = self.ask('--diff-file', str(self.other), name='checker')
        self.assertEqual((code, r.get('status')), (0, 'ok'), r)
        self.assertEqual(self.returned()[-1]['host'].get('reviewed'), hashlib.sha256(self.other.read_bytes()).hexdigest())

    def test_reviewed_base_full_sha_also_for_relative_head(self):
        self.approved()
        self.commit({'b.txt': 'bee changed MARK-B2\n'})
        full = self.git('rev-parse', 'HEAD~1').strip()
        self.assertRegex(full, r'^[0-9a-f]{40}$')
        for base in (full, 'HEAD~1'):
            with self.subTest(base=base):
                code, r = self.ask('--base', base, name='asker')
                self.assertEqual((code, r.get('status')), (0, 'ok'), r)
                host = self.returned()[-1]['host']
                self.assertEqual(host.get('reviewed'), self.base_diff_sha(full))
                self.assertEqual(host.get('base'), full)
                self.assertIn('soát ' + host['reviewed'][:12], self.returned()[-1].get('label') or '')

    def test_reviewed_absent_without_diff_and_write_mode_unchanged(self):
        self.approved()
        code, r = self.ask('--diff-file', str(self.other), name='checker')             # the control: a diff earns the mark
        self.assertEqual(code, 0, r)
        self.assertTrue(self.returned()[-1]['host'].get('reviewed'))
        self.reply('Fine again.')
        code, r = self.ask(name='checker')
        self.assertEqual(code, 0, r)
        self.assertNotIn('reviewed', self.returned()[-1]['host'])
        self.reply(_tv.fenced(CHANGE))
        code, w = self.ask(name='coder')
        host = self.returned()[-1]['host']
        self.assertEqual((code, w.get('status'), host.get('patch')), (0, 'ok', w.get('patch')))
        self.assertNotIn('reviewed', host)
        self.assertNotIn('soát', self.returned()[-1].get('label') or '')

    # ---- page ----
    def story(self):
        from onecrew.v2 import tracking_rounds
        return tracking_rounds.story(self.state, 'P1')

    def test_page_marks_patch_and_review_in_displayed_text(self):
        self.approved()
        self.reply(_tv.fenced(CHANGE)); code, w = self.ask(name='coder')
        patch_sha = w['patch']
        self.reply('Other diff fine MARK-R1-4471.')
        self.ask('--diff-file', str(self.other), name='checker')
        self.commit({'b.txt': 'bee changed MARK-B2\n'})
        full = self.git('rev-parse', 'HEAD~1').strip()
        self.reply('Fine MARK-R2-9902.')
        self.ask('--base', 'HEAD~1', name='asker')
        story = self.story()
        file_sha, base_sha = hashlib.sha256(self.other.read_bytes()).hexdigest(), self.base_diff_sha(full)
        one, two = [shown(e) for e in leaves(story, 'MARK-R1-4471')], [shown(e) for e in leaves(story, 'MARK-R2-9902')]
        self.assertTrue(one and two, json.dumps(story, ensure_ascii=False, default=str)[:600])
        for text in one:
            self.assertIn('soát ' + file_sha[:12], text)
            self.assertNotIn(base_sha[:12], text)
        for text in two:
            self.assertIn('soát ' + base_sha[:12], text)
            self.assertNotIn(file_sha[:12], text)
        wrote = [shown(e) for e in leaves(story, 'MARK-ANSWER-3321')] + [shown(e) for e in leaves(story, 'Done.')]
        self.assertTrue(any('patch ' + patch_sha[:12] in t for t in wrote), wrote)

    def test_page_review_without_skill_shows_no_skill(self):
        self.approved()
        self.reply('Fine PLAIN-ANSWER-7732.')
        self.ask('--diff-file', str(self.other), name='checker')
        reviewed = hashlib.sha256(self.other.read_bytes()).hexdigest()
        texts = [shown(e) for e in leaves(self.story(), 'PLAIN-ANSWER-7732')]
        self.assertTrue(texts)
        for text in texts:
            self.assertIn('soát ' + reviewed[:12], text)
            self.assertNotIn('kỹ năng', text)


only_own(SoatsoEngine)


class TestSoatsoAssignment(SoatsoEngine):
    def test_assignment_engine_lines_in_list_file_and_generated_guide(self):
        from onecrew.v2 import assignment
        engines = {'soat': ('kiro', 'gpt-5.6-sol', ['Read'], True), 'sua': ('kiro', 'grok-4.7', None, False),
                   'csoat': ('codex', 'gpt-5.6', ['Read', 'Grep'], True), 'csua': ('codex', 'gpt-5.6', ['Read', 'Edit'], False)}
        block = assignment.normalize({'guide': 'g\n', 'roles': [_tv.role(k, e, m, t) for k, (e, m, t, _) in engines.items()]
                                      + [_tv.role('thuong', None, 'claude-sonnet-5-5', ['Read'])]}, None)
        want = {k: v[3] for k, v in engines.items()}
        for where, text in (('list', assignment.list_file(block)), ('guide', assignment.generated(block).get(assignment.LOCAL_GUIDE, ''))):
            with self.subTest(where=where):
                self.assertEqual(role_lines(text, want), {k: True for k in want}, text)
                self.assertFalse([l for l in text.splitlines() if 'engine-role run' in l and '--role thuong' in l])


only_own(TestSoatsoAssignment)


class TestSoatsoSkill(SoatsoEngine):
    BODY = '---\nname: soat-khac-hang\ndescription: review rubric\n---\n\nRUBRIC-MARK-6620 grade BLOCKER SHOULD NIT\n'

    def setUp(self):
        # a skill file lives at <state>/skills/<64 hex>/<id>/<64 hex>/.oc-<32 hex>.tmp: with a long TEMP the path passes Windows' 260 characters,
        # so the temporary folders of this class go under a short parent (made here, removed after) when TEMP is long
        current = tempfile.gettempdir()
        if len(current) > 24:
            short = Path(os.path.splitdrive(current)[0] + os.sep) / 'osk'
            short.mkdir(exist_ok=True)
            patch_dir = mock.patch.object(tempfile, 'tempdir', str(short))
            patch_dir.start(); self.addCleanup(self._rmdir_quiet, short); self.addCleanup(patch_dir.stop)
        super().setUp()
        self.src = self.base / 'SKILL.md'
        self.src.write_bytes(self.BODY.encode('utf-8'))
        self.other = self.base / 'khac2.diff'
        self.other.write_bytes(b'--- a/b.txt\n+++ b/b.txt\n@@ -1 +1 @@\n-bee MARK-B-5150\n+bee SKILL-MARK-1\n')

    @staticmethod
    def _rmdir_quiet(path):
        try:
            path.rmdir()
        except OSError:
            pass

    def cli(self, *args):
        """`onecrew --project --state-root ...` in its own process with the AI-session marks kept as in a verdict: (code, JSON or None, tail)."""
        done = subprocess.run([sys.executable, '-B', '-m', 'onecrew', '--project', str(self.root), '--state-root', str(self.state), *args], capture_output=True,
                              cwd=str(REPO), timeout=240, env=isolated_env(self.base, HOME=str(self.home), USERPROFILE=str(self.home)))
        text = done.stdout.decode('utf-8', 'replace')
        try:
            value = json.loads(text)
        except ValueError:
            value = None
        return done.returncode, value, (text + done.stderr.decode('utf-8', 'replace'))[-400:]

    def owner_fixture(self):
        """The owner's verbs inside THIS temporary ledger only: the AI-session marks are lifted for the call, as approve_row writes plan.approved."""
        return (mock.patch.dict(os.environ, {k: v for k, v in os.environ.items() if k not in AI_ENV}, clear=True),
                mock.patch('onecrew.interventions.in_ai_session', lambda: False))

    def approve_skill(self, revision):
        from onecrew import skills
        buf = io.StringIO()
        env, ai = self.owner_fixture()
        with env, ai, contextlib.redirect_stdout(buf):
            code = skills.main(['--project', str(self.root), '--state-root', str(self.state), 'skills', 'approve', 'soat-khac-hang', '--revision', revision,
                                '--reference', 'test: owner approves'])
        try:
            value = json.loads(buf.getvalue())
        except ValueError:
            value = None
        return code, value

    def proposed(self):
        code, value, tail = self.cli('skills', 'propose-file', 'soat-khac-hang', '--file', str(self.src))
        self.assertEqual(code, 0, tail)
        self.assertEqual((value or {}).get('status'), 'proposed', tail)
        self.assertTrue((value or {}).get('revision'), tail)
        return value['revision']

    def pinned(self, revision, approve=True):
        """A plan with a Kiro role 'soat' pinned to the skill (and a plain Kiro role), approved in the temporary ledger; the skill approved too."""
        soat = _tv.role('soat', 'kiro', 'gpt-5.6-sol', ['Read']); soat.update(skill='soat-khac-hang', skill_revision=revision)
        self.approved(block=self.block([soat, _tv.role('vaikhac', 'kiro', 'gpt-5.6-sol', ['Read'])]))
        if approve:
            code, value = self.approve_skill(revision)
            self.assertEqual((code, (value or {}).get('status')), (0, 'approved'), value)

    def refused_run(self, name='soat'):
        before, calls = len(self.rows()), len(self.calls())
        code = self.ask('--diff-file', str(self.other), name=name)[0]
        self.assertEqual(code, 2)
        self.assertEqual((len(self.calls()), len(self.rows())), (calls, before), 'no Kiro call and no ledger row')

    def ran(self):
        self.reply('Fine SKILL-ANSWER-7731.')
        code, r = self.ask('--diff-file', str(self.other), name='soat')
        self.assertEqual((code, r.get('status')), (0, 'ok'), r)
        return r

    # ---- propose-file ----
    def test_skill_propose_file_command_records_proposed_not_approved(self):
        from onecrew import skills
        rev = self.proposed()
        with self.ledger.transaction() as conn:
            record = skills.records(self.ledger, conn).get('soat-khac-hang') or {}
        self.assertEqual((record.get('status'), record.get('revision')), ('proposed', rev))
        code, value, tail = self.cli('skills', 'propose-file', 'soat-khac-hang', '--file', str(self.src))          # the same file: not a new owner decision
        self.assertEqual(code, 0, tail)

    def test_skill_propose_file_refuses_missing_file(self):
        self.proposed()                                                                                      # the control: a real file is accepted
        code, _, tail = self.cli('skills', 'propose-file', 'soat-khac-hang', '--file', str(self.base / 'missing' / 'SKILL.md'))
        self.assertNotEqual(code, 0, tail)

    # ---- pin refusals ----
    def test_skill_wrong_role_pin_refused_kiro_pair_accepted(self):
        from onecrew import skills  # noqa: F401  (the module that owns the pin exists)
        from onecrew.v2 import plan as plans
        from tests.v2_fixture import AUTHOR
        rev = self.proposed()
        good = _tv.role('x', 'kiro', 'gpt-5.6-sol', ['Read']); good.update(skill='soat-khac-hang', skill_revision=rev)
        plans.propose(self.ledger, 'PGOOD', self.raw(self.block([good])), AUTHOR)         # a Kiro role with both keys is kept
        bad = {'codex': dict(_tv.role('x', 'codex', 'gpt-5.6', ['Read']), skill='soat-khac-hang', skill_revision=rev),
               'claude': dict(_tv.role('x', None, 'claude-sonnet-5-5', ['Read']), skill='soat-khac-hang', skill_revision=rev),
               'kiro-only-skill': dict(_tv.role('x', 'kiro', 'gpt-5.6-sol', ['Read']), skill='soat-khac-hang'),
               'kiro-only-revision': dict(_tv.role('x', 'kiro', 'gpt-5.6-sol', ['Read']), skill_revision=rev),
               'revision-chars': dict(_tv.role('x', 'kiro', 'gpt-5.6-sol', ['Read']), skill='soat-khac-hang', skill_revision='../bad rev')}
        from onecrew.ledger import LedgerError
        for i, (kind, value) in enumerate(bad.items()):
            with self.subTest(kind=kind), self.assertRaises(LedgerError):
                plans.propose(self.ledger, f'PX{i}', self.raw(self.block([value])), AUTHOR)

    # ---- the run ----
    def test_skill_unapproved_refused_then_runs_after_approval(self):
        rev = self.proposed()
        self.pinned(rev, approve=False)
        self.refused_run()
        code, value = self.approve_skill(rev)
        self.assertEqual((code, (value or {}).get('status')), (0, 'approved'))
        self.ran()

    def test_skill_agent_file_prompt_tools_and_passes_agent(self):
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        call = self.agent_calls()[-1]
        args = call['args']
        self.assertIn('--agent', args)
        name = args[args.index('--agent') + 1]
        self.assertIn('--no-interactive', args)
        self.assertEqual(name, 'onecrew-soat')
        cfg = json.loads(call['agents'][f'{name}.json'])
        self.assertIn('RUBRIC-MARK-6620', str(cfg.get('prompt')))
        self.assertTrue(set(cfg.get('tools') or []) <= {'fs_read'} and cfg.get('tools'), cfg)
        self.assertTrue(set(cfg.get('allowedTools') or []) <= {'fs_read'}, cfg)
        self.assertNotIn(str(self.root), call['cwd'])                                  # the scratch folder, not the project
        self.assertNotIn(str(self.home), call['cwd'])
        self.assertTrue(os.path.isabs(call['cwd']))
        self.reply('Fine PLAIN-ANSWER-7732.')
        self.ask('--diff-file', str(self.other), name='vaikhac')
        self.assertNotIn('--agent', self.agent_calls()[-1]['args'])                    # a Kiro role without a skill has no agent

    def test_skill_no_global_kiro_home_touched(self):
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        self.assertTrue(self.agent_calls() and '--agent' in self.agent_calls()[-1]['args'])        # the control: the agent really ran
        self.assertFalse((self.home / '.kiro').exists())
        self.assertFalse(list(self.root.rglob('.kiro')))

    def test_skill_host_ledger_row_has_id_and_body_sha(self):
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        host = self.returned()[-1]['host']
        self.assertEqual(host.get('skill'), 'soat-khac-hang')
        self.assertEqual(host.get('skill_sha'), hashlib.sha256(self.BODY.encode('utf-8')).hexdigest())
        self.assertEqual(host.get('reviewed'), hashlib.sha256(self.other.read_bytes()).hexdigest())

    def test_skill_tampered_file_refused(self):
        from onecrew import skills
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        path = skills.skill_path(self.ledger, {'id': 'soat-khac-hang', 'revision': rev}); keep = path.read_bytes()
        path.write_bytes(keep + b'\nhand edit\n')
        try:
            self.refused_run()
        finally:
            path.write_bytes(keep)
        self.ran()                                                                      # put back: it runs again

    def test_skill_stale_pinned_revision_refused(self):
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        self.src.write_bytes((self.BODY + 'second version\n').encode('utf-8'))
        code, value, tail = self.cli('skills', 'propose-file', 'soat-khac-hang', '--file', str(self.src))
        self.assertEqual(code, 0, tail)
        self.assertNotEqual((value or {}).get('revision'), rev)
        self.assertEqual(self.approve_skill(value['revision'])[0], 0)
        self.refused_run()                                                              # the role is still pinned to the older revision

    def test_skill_revoked_refused(self):
        from onecrew import skill_delivery
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        env, ai = self.owner_fixture()
        with env, ai:
            skill_delivery.revoke(self.ledger, 'soat-khac-hang', 'test: revoked')
        self.refused_run()

    def test_skill_write_mode_role_loads_no_skill(self):
        rev = self.proposed()
        sua = _tv.role('suaskill', 'kiro', 'gpt-5.6-sol', ['Read', 'Edit']); sua.update(skill='soat-khac-hang', skill_revision=rev)
        self.approved(block=self.block([sua]))
        code, value = self.approve_skill(rev)
        self.assertEqual((code, (value or {}).get('status')), (0, 'approved'), value)
        self.reply(_tv.fenced(CHANGE))
        code, w = self.ask(name='suaskill')
        self.assertEqual((code, w.get('status'), w.get('mode')), (0, 'ok', 'write'), w)
        call = self.agent_calls()[-1]
        self.assertNotIn('--agent', call['args'])                                      # write mode: no skill agent
        self.assertEqual(call['agents'], {})
        ret = self.returned()[-1]
        self.assertNotIn('skill', ret['host'])
        self.assertNotIn('skill_sha', ret['host'])
        self.assertNotIn('kỹ năng', ret.get('label') or '')
        self.assertEqual(ret['host'].get('patch'), w.get('patch'))

    # ---- page with a skill ----
    def test_page_skill_id_and_sha_with_review_mark_only_on_the_skill_reply(self):
        rev = self.proposed()
        self.pinned(rev)
        self.ran()
        self.reply('Fine PLAIN-ANSWER-7732.')
        self.ask('--diff-file', str(self.other), name='vaikhac')
        story = self.story()
        skill_sha = hashlib.sha256(self.BODY.encode('utf-8')).hexdigest()
        reviewed = hashlib.sha256(self.other.read_bytes()).hexdigest()
        with_skill = [shown(e) for e in leaves(story, 'SKILL-ANSWER-7731')]
        plain = [shown(e) for e in leaves(story, 'PLAIN-ANSWER-7732')]
        self.assertTrue(with_skill and plain)
        for text in with_skill:
            self.assertIn('kỹ năng soat-khac-hang ' + skill_sha[:12], text)
            self.assertIn('soát ' + reviewed[:12], text)
        for text in plain:
            self.assertIn('soát ' + reviewed[:12], text)
            self.assertNotIn('soat-khac-hang', text)
            self.assertNotIn(skill_sha[:12], text)


only_own(TestSoatsoSkill)


if __name__ == '__main__':
    unittest.main()
