"""VAINGOAI1: a role of the assignment block run by an outside engine (codex or kiro), `onecrew engine-role run`.

Every CLI here is a FAKE: one Python script, written into a temporary folder, that records its argv, working directory and stdin and answers in
the format of the CLI it stands for; it is reached only through ONECREW_CODEX_CLI and ONECREW_KIRO_CLI. Ledgers and git repositories are
temporary, and the owner's approval is the plan.approved row written straight into the temporary ledger (no owner verb is run, no environment
variable that names an AI session is touched). A module only the new code has is loaded inside a case through need(), which fails BY ASSERTION.
"""
import ast
import contextlib
import copy
import hashlib
import importlib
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

from onecrew.ledger import Ledger, LedgerError
from onecrew.snapshots import Snapshots
from onecrew.v2 import assignment, cli, exchange, ownership, plan as plans, providers
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

FAKE_KEY = 'Zq7MadeUpVaiNgoaiBody4417xY'     # given a known key shape only at run time
LEAD_MODEL = 'claude-sonnet-5-5'


def role(name, engine=None, model=None, tools=None):
    value = {'name': name, 'description': 'Does ' + name, 'prompt': 'You are ' + name + '.'}
    if engine is not None: value['engine'] = engine
    if model is not None: value['model'] = model
    if tools is not None: value['tools'] = tools
    return value


ROLES = [role('coder', 'codex', 'm-test', ['Read', 'Edit']), role('checker', 'codex', 'gpt-5-codex', ['Read', 'Grep']),
         role('asker', 'kiro', 'claude-haiku-4.5', ['Read']), role('anyone', 'codex', 'm-test'),
         role('plain', None, LEAD_MODEL, ['Read']), role('mate', 'claude', LEAD_MODEL)]
GUIDE = 'Guide of the task.\n'
OWNED = ['a.txt', 'b.txt', 'src']
ANSWER = 'Looks fine: a.txt line 1 MARK-ANSWER-3321.'
CHANGE = '--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-one\n+two\n'
LAST_LINE = 'The last line 8842.'


def fenced(*diffs, lead='Done.'):
    return lead + '\n' + ''.join(f'```diff\n{d}```\n' for d in diffs) + LAST_LINE


FAKE = r'''import json, os, sys, time
from pathlib import Path
here = Path(__file__).parent
tag, args = sys.argv[1], sys.argv[2:]
stdin = sys.stdin.buffer.read().decode('utf-8')
with (here / 'calls.jsonl').open('a', encoding='utf-8') as log:
    log.write(json.dumps({'tag': tag, 'args': args, 'cwd': os.getcwd(), 'listing': os.listdir('.'), 'stdin': stdin,
                          'api_key': 'OPENAI_API_KEY' in os.environ}) + '\n')
mode = (here / 'mode.txt').read_text(encoding='utf-8')
answer = (here / 'answer.txt').read_text(encoding='utf-8')
def emit(*events):
    for event in events: print(json.dumps(event), flush=True)
if mode == 'sleep': time.sleep(30)
if tag == 'codex':
    if mode == 'quota': emit({'type': 'turn.failed', 'error': {'message': "You've hit your usage limit."}}); sys.exit(1)
    if mode == 'filechange': emit({'type': 'item.completed', 'item': {'type': 'file_change', 'changes': []}})
    if mode != 'empty': emit({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': answer}})
    emit({'type': 'turn.completed', 'usage': {'input_tokens': 7, 'output_tokens': 5}})
    if mode == 'exit': sys.stderr.write('the CLI broke'); sys.exit(3)
else:
    chunk = {'type': 'update', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': answer}}}}
    emit(chunk, {'type': 'runFinished', 'data': {'status': 'success', 'finalTextTruncated': False}})
'''


class TestVaiNgoai(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root, self.state, self.fake = self.base / 'project', self.base / 'state', self.base / 'fake'
        self.root.mkdir(); self.fake.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost'), ('config', 'core.autocrlf', 'false')):
            self.git(*args)
        self.commit({'a.txt': 'one\n', 'b.txt': 'bee MARK-B-5150\n', 'out.txt': 'out MARK-OUT-6161\n'})
        self.ledger = Ledger(self.root, self.state)
        script = self.fake / 'fake_cli.py'
        script.write_text(FAKE, encoding='utf-8')
        env = patch.dict(os.environ, {providers.CLI_ENV[p]: json.dumps([sys.executable, str(script), p]) for p in ('codex', 'kiro')})
        env.start(); self.addCleanup(env.stop)
        self.mode('ok'); self.reply(ANSWER)

    # ---- helpers -----------------------------------------------------------------------------------------------------------------------
    def need(self, name='onecrew.v2.engine_role'):
        try:
            return importlib.import_module(name)
        except ImportError as error:
            self.fail(f'{name} is missing: {error}')

    def git(self, *args, data=None):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True, input=data).stdout.decode().strip()

    def commit(self, files):
        for rel, text in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_bytes(text.encode('utf-8'))
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'files')

    def mode(self, value):
        (self.fake / 'mode.txt').write_text(value, encoding='utf-8')

    def reply(self, text):
        (self.fake / 'answer.txt').write_text(text, encoding='utf-8')

    def calls(self):
        path = self.fake / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

    def block(self, roles=None, **extra):
        return {'guide': GUIDE, 'roles': copy.deepcopy(ROLES if roles is None else roles), **extra}

    def kept(self, block, contract_models=None):
        try:
            return assignment.normalize(block, contract_models)
        except LedgerError as error:
            self.fail(f'the block is refused: {error}')

    def raw(self, block, models=None):
        value = sourced(plan_json(), decisions=[DECISION])
        value['scope'] = {'owned': list(OWNED)}
        if block is not None: value['assignment'] = block
        if models is not None: value['models'] = models
        return value

    def propose(self, name='P1', block=None, models=None, bare=False):
        try:
            return plans.propose(self.ledger, name, self.raw(None if bare else block or self.block(), models), AUTHOR)
        except LedgerError as error:
            self.fail(f'propose refused: {error}')

    def approve_row(self, name='P1'):
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.approved', {
                'plan': name, 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'], 'by': 'owner',
                'reference': 'fixture: approved in the owner terminal', 'ticked': [], 'chosen': None, 'base_artifact': None})

    def approved(self, **kw):
        self.propose(**kw)
        self.approve_row(kw.get('name', 'P1'))

    def onecrew(self, *args):
        """(exit code, stdout) of the router, in this process."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(['--project', str(self.root), '--state-root', str(self.state), *args])
        return code, out.getvalue()

    def ask(self, *extra, name='coder', ask='Do the work MARK-ASK-7007.', plan='P1'):
        code, out = self.onecrew('engine-role', 'run', plan, '--role', name, '--ask', ask, *extra)
        return code, json.loads(out)

    def events(self):
        with self.ledger.transaction() as conn:
            return [(r['task_id'], r['kind'], json.loads(r['payload'])) for r in conn.execute('SELECT task_id, kind, payload FROM events ORDER BY seq')]

    def rows(self):
        return [payload for _, kind, payload in self.events() if kind == 'hook.exchange']

    def returned(self):
        return [r for r in self.rows() if r['direction'] == 'return']

    def patches(self):
        return sorted((self.state / 'engine-role').rglob('*.patch'))

    def last_stdin(self):
        return self.calls()[-1]['stdin']

    def refused(self, cause, *extra, **kw):
        before, calls = len(self.rows()), len(self.calls())
        code, out = self.ask(*extra, **kw)
        self.assertNotEqual(code, 0)
        self.assertRegex(out.get('error', ''), cause)
        self.assertEqual((len(self.rows()), len(self.calls())), (before, calls), 'no row and no engine')

    def failed(self, status, cause='', *extra, **kw):
        """One run that ends `status`: a delegate and one return row, no patch, exit 1."""
        before = len(self.rows())
        code, out = self.ask(*extra, **kw)
        self.assertEqual((code, out.get('status')), (1, status), out)
        new = self.rows()[before:]
        self.assertEqual([r['direction'] for r in new], ['delegate', 'return'])
        row = new[-1]
        self.assertEqual(row['host']['status'], status)
        self.assertTrue(row['text'].startswith(status), row['text'])
        self.assertRegex(row['text'], cause)
        self.assertNotIn('patch', row['host'])
        self.assertNotIn('patch', out)
        self.assertEqual(self.patches(), [])
        return out

    # ---- A: the block ------------------------------------------------------------------------------------------------------------------
    def test_engine_role_codex_or_kiro_is_kept_with_its_model(self):
        self.need()
        kept = {r['name']: r for r in self.kept(self.block())['roles']}
        self.assertEqual({n: (r.get('engine'), r.get('model')) for n, r in kept.items() if n in ('coder', 'asker', 'mate', 'plain')},
                         {'coder': ('codex', 'm-test'), 'asker': ('kiro', 'claude-haiku-4.5'), 'mate': ('claude', LEAD_MODEL), 'plain': (None, LEAD_MODEL)})
        self.assertNotIn('engine', kept['plain'])

    def test_engine_role_without_model_is_refused(self):
        self.need()
        for engine in ('codex', 'kiro'):
            with self.assertRaisesRegex(LedgerError, r'assignment\.roles\[coder\]\.model'):
                assignment.normalize(self.block([role('coder', engine)]))

    def test_unknown_engine_is_refused(self):
        self.need()
        for bad in ('gemini', '', 'Codex', 1):
            with self.assertRaisesRegex(LedgerError, r'assignment\.roles\[coder\]\.engine'):
                assignment.normalize(self.block([role('coder', bad, 'm-test')]))

    def test_engine_role_model_is_not_held_to_the_claude_model_list(self):
        self.need()
        roles = [role('coder', 'codex', 'gpt-5-codex'), role('plain', None, LEAD_MODEL)]
        kept = self.kept(self.block(roles, models=[LEAD_MODEL]), [LEAD_MODEL])
        self.assertEqual(kept['roles'][0]['model'], 'gpt-5-codex')
        with self.assertRaisesRegex(LedgerError, r'assignment\.roles\[plain\]\.model'):
            assignment.normalize(self.block([role('plain', None, 'claude-unlisted-1')], models=[LEAD_MODEL]), [LEAD_MODEL])

    def test_allowed_models_leave_out_engine_roles(self):
        self.need()
        self.assertEqual(assignment.allowed_models(self.kept(self.block())), [LEAD_MODEL])

    def test_generated_writes_no_role_file_for_an_engine_role(self):
        self.need()
        files = assignment.generated(self.kept(self.block()))
        self.assertEqual(sorted(files), ['.claude/agents/mate.md', '.claude/agents/plain.md', 'CLAUDE.local.md'])

    def test_summary_line_and_list_file_name_the_engine(self):
        self.need()
        block = self.kept(self.block())
        for lang in ('vi', 'en'):
            line = assignment.summary_line(block, lang)
            self.assertIn('coder (Read, Edit; codex m-test)', line)
            self.assertIn('asker (Read; kiro claude-haiku-4.5)', line)
            self.assertIn(f'plain (Read; {LEAD_MODEL})', line)
        listed = assignment.list_file(block)
        self.assertIn('- model: m-test (engine codex)', listed)
        self.assertIn('- model: claude-haiku-4.5 (engine kiro)', listed)
        self.assertIn(f'- model: {LEAD_MODEL}\n', listed)

    def test_user_roles_file_is_offered_after_the_repo_template_never_applied(self):
        self.need()
        self.state.mkdir(exist_ok=True)
        user = self.state / 'assignment-roles.json'
        value = self.block([role('mine', 'codex', 'm-test')])
        user.write_text(json.dumps(value), encoding='utf-8-sig')
        offer = lambda: assignment.offered_template(self.state, self.ledger.project_id)
        self.assertEqual(offer(), self.kept(value))
        shown = self.propose(bare=True)
        self.assertIn('assignment_template', shown)
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        self.assertNotIn('assignment', plans.load(self.ledger, state)[0])
        kept = assignment.template_path(self.state, self.ledger.project_id)
        kept.parent.mkdir(parents=True)
        kept.write_text(json.dumps({'block': self.block([role('theirs', None, LEAD_MODEL)])}), encoding='utf-8')
        self.assertEqual([r['name'] for r in offer()['roles']], ['theirs'])
        kept.unlink()
        for broken in ('{not json', '[]', json.dumps({'guide': 'g', 'roles': [role('x', 'codex')]})):
            user.write_text(broken, encoding='utf-8')
            self.assertIsNone(offer())

    # ---- A: the command and its router ---------------------------------------------------------------------------------------------------
    def test_engine_role_is_a_registered_group_and_routes(self):
        module = self.need()
        self.assertIn('engine-role', cli.GROUPS)
        with patch.object(module, 'main', return_value=7) as main:
            self.assertEqual(self.onecrew('engine-role', 'run', 'P1', '--role', 'coder', '--ask', 'x')[0], 7)
        main.assert_called_once()
        with patch('onecrew.v2.engine_cli.main', return_value=9):
            self.assertEqual(self.onecrew('engine', 'state')[0], 9)

    def test_owner_verbs_are_still_refused_by_the_router(self):
        self.need()
        with patch.object(ownership, 'in_ai_session', return_value=True), \
                patch('onecrew.v2.plan_cli.main') as planned, patch('onecrew.v2.owner_cli.main') as owned:
            for words in (('plan', 'approve', 'P1'), ('owner', 'answer', 'P1')):
                code, out = self.onecrew(*words)
                self.assertEqual(code, 2)
                self.assertIn('refused', json.loads(out)['error'])
            self.assertIsNone(ownership.refuse_argv(['engine-role', 'run', 'P1', '--role', 'coder', '--ask', 'x']))
        planned.assert_not_called(); owned.assert_not_called()

    def test_run_refuses_unapproved_plan_unknown_role_claude_role_and_no_block(self):
        self.need()
        self.propose()
        self.refused('not approved')
        self.refused('No plan named P9', plan='P9')
        self.propose(name='P2', bare=True)
        self.approve_row('P2')
        self.refused('no assignment block', plan='P2')
        self.approve_row('P1')
        self.refused('nobody is not in the approved assignment block', name='nobody')
        self.refused('claude role', name='plain')
        self.refused('claude role', name='mate')
        self.approved(name='P3', models={'claude': [LEAD_MODEL], 'codex': ['gpt-5-codex'], 'kiro': ['claude-haiku-4.5']})
        self.refused("not in the contract's models list", plan='P3')
        plans.amend(self.ledger, 'P1', self.raw(self.block(ROLES + [role('later', 'codex', 'm-test')])), 'one more role', AUTHOR)
        self.refused('not approved', name='later')

    def test_mode_follows_the_role_tools(self):
        self.need()
        self.approved()
        self.reply(fenced(CHANGE))
        for name, expected in (('coder', 'write'), ('anyone', 'write'), ('checker', 'read')):
            code, out = self.ask(name=name)
            self.assertEqual((code, out['mode']), (0, expected), out)
            self.assertEqual(self.returned()[-1]['host']['mode'], expected)
            self.assertEqual('```diff' in self.last_stdin(), expected == 'write')

    def test_codex_argv_read_only_empty_cwd_stdin_and_the_role_model(self):
        self.need()
        self.approved()
        self.reply(fenced(CHANGE))
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'made-up-' + 'value'}):
            self.assertEqual(self.ask()[0], 0)
        call, = self.calls()
        self.assertEqual(call['args'], ['exec', '-s', 'read-only', '--ephemeral', '--skip-git-repo-check', '-m', 'm-test', '--json', '--color', 'never', '-'])
        self.assertIn('MARK-ASK-7007', call['stdin'])
        self.assertEqual(call['listing'], [])
        self.assertFalse(Path(call['cwd']).resolve().is_relative_to(self.root))
        self.assertFalse(call['api_key'])

    def test_kiro_short_prompt_as_argument_long_prompt_on_stdin(self):
        self.need()
        self.approved()
        head = ['chat', '--no-interactive', '--trust-tools=fs_read', '--model', 'claude-haiku-4.5', '--output-format', 'stream-json']
        code, out = self.ask(name='asker')
        self.assertEqual((code, out['report']), (0, ANSWER), out)
        short = self.calls()[-1]
        self.assertEqual((short['args'][:-1], short['stdin']), (head, ''))
        self.assertIn('MARK-ASK-7007', short['args'][-1])
        self.assertLessEqual(len(short['args'][-1]), providers.KIRO_ARG_CAP)
        self.assertEqual(self.ask(name='asker', ask='long ' * 4000)[0], 0)
        long = self.calls()[-1]
        self.assertEqual(long['args'], head)
        self.assertGreater(len(long['stdin']), providers.KIRO_ARG_CAP)
        self.assertEqual(self.returned()[-1]['vendor'], providers.reviewer_vendor('kiro', 'claude-haiku-4.5'))

    def test_prompt_is_frame_ask_files_and_diff_only(self):
        module = self.need()
        self.approved()
        given = self.base / 'given.diff'
        given.write_bytes(b'DIFF-MARK-9119\n')
        self.assertEqual(self.ask('--files', 'b.txt', '--diff-file', str(given), name='checker', ask='ASK-TEXT')[0], 0)
        self.assertEqual(self.last_stdin().replace('\r\n', '\n'),
                         module.FRAME['read'] + '\n## Task\nASK-TEXT\n\n## File: b.txt\nbee MARK-B-5150\n\n## Diff\nDIFF-MARK-9119\n')

    def test_files_must_be_tracked_files_of_the_project(self):
        self.need()
        self.commit({'d/in.txt': 'inside\n'})
        self.approved()
        (self.root / 'loose.txt').write_text('untracked\n')
        outside = self.base / 'outside'; outside.mkdir()
        (outside / 'in.txt').write_text('MARK-OUTSIDE\n')
        blob = self.git('hash-object', '-w', '--stdin', data=b'../outside/in.txt')
        self.git('update-index', '--add', '--cacheinfo', f'120000,{blob},link.txt')
        (self.root / 'link.txt').write_bytes(b'../outside/in.txt')
        (self.root / 'd' / 'in.txt').unlink(); (self.root / 'd').rmdir()
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(outside), str(self.root / 'd'))
            self.addCleanup(os.rmdir, self.root / 'd')
        else:
            os.symlink(outside, self.root / 'd')
            self.addCleanup(os.unlink, self.root / 'd')
        for bad in ('../outside/in.txt', str(outside / 'in.txt'), '.git/config', 'loose.txt', 'none.txt', 'link.txt', 'd/in.txt', 'a.txt,loose.txt'):
            self.refused('--files', '--files', bad)

    def test_prompt_over_cap_is_refused_without_calling_the_engine(self):
        self.need()
        self.commit({'big.txt': 'x' * 121_000})
        self.approved()
        self.refused('too_big', '--files', 'big.txt')
        given = self.base / 'big.diff'
        given.write_bytes(b'+' + b'y' * 119_990)
        self.refused('too_big', '--diff-file', str(given))

    def test_diff_file_and_git_base_both_work(self):
        self.need()
        self.approved()
        given = self.base / 'given.diff'
        given.write_bytes(b'DIFF-MARK-9119\n')
        self.assertEqual(self.ask('--diff-file', str(given), name='checker')[0], 0)
        self.assertIn('DIFF-MARK-9119', self.last_stdin())
        (self.root / 'a.txt').write_bytes(b'changed-MARK\n')
        self.assertEqual(self.ask('--base', 'HEAD', name='checker')[0], 0)
        self.assertIn('+changed-MARK', self.last_stdin())
        self.refused('--base', '--base=--output=written.txt')
        self.refused('--base', '--base', 'no-such-ref')
        self.assertFalse((self.root / 'written.txt').exists())

    def test_no_model_or_engine_default_in_the_module(self):
        module = self.need()
        for option in ('--model', '--engine'):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.ask(option, 'm-other')
        source = Path(module.__file__).read_text(encoding='utf-8')
        ids = re.compile(r'(?i)(claude-|gpt-|gemini-)\S*|o[1-9]([-.]\S*)?|\S*astra\S*')
        self.assertEqual([n.value for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and ids.fullmatch(n.value)], [])
        self.assertNotRegex(source, '(?i)default_model')
        self.approved()
        self.reply(fenced(CHANGE))
        self.assertEqual(self.ask()[0], 0)
        args = self.calls()[-1]['args']
        self.assertEqual(args[args.index('-m') + 1], 'm-test')

    # ---- A: the patch --------------------------------------------------------------------------------------------------------------------
    def test_valid_patch_is_stored_raw_with_its_sha_and_not_applied(self):
        self.need()
        self.approved()
        self.reply(fenced(CHANGE))
        code, out = self.ask()
        self.assertEqual((code, out['status']), (0, 'ok'), out)
        sha = hashlib.sha256(CHANGE.encode()).hexdigest()
        stored, = self.patches()
        self.assertEqual(stored, self.state / 'engine-role' / 'P1' / f'{out["call_id"]}.patch')
        self.assertEqual(stored.read_bytes(), CHANGE.encode())
        self.assertEqual((out['patch'], out['patch_file']), (sha, str(stored)))
        self.assertIn(LAST_LINE, out['report'])
        self.assertEqual(out['review_lines'], [f'SOAT {sha[:12]} DAT', f'SOAT {sha[:12]} KHONG'])
        row = self.returned()[-1]
        self.assertEqual(row['host']['patch'], sha)
        self.assertTrue(row['label'].endswith(f'patch {sha[:12]}'), row['label'])
        self.assertEqual((self.root / 'a.txt').read_bytes(), b'one\n')
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all'), '')

    def test_patch_outside_scope_owned_is_out_of_scope(self):
        self.need()
        self.approved()
        rename = lambda a, b, word='rename': f'diff --git a/{a} b/{b}\nsimilarity index 100%\n{word} from {a}\n{word} to {b}\n'
        for diff in ('--- a/out.txt\n+++ b/out.txt\n@@ -1 +1 @@\n-out MARK-OUT-6161\n+in\n', rename('a.txt', 'gone.txt'),
                     rename('out.txt', 'src/new.txt'), rename('out.txt', 'src/copy.txt', 'copy'),
                     'diff --git a/out.txt b/out.txt\ndeleted file mode 100644\n--- a/out.txt\n+++ /dev/null\n@@ -1 +0,0 @@\n-out MARK-OUT-6161\n'):
            self.reply(fenced(diff))
            self.failed('out_of_scope', 'scope.owned')

    def test_bad_paths_symlink_mode_change_and_binary_are_bad_patch(self):
        self.need()
        self.approved()
        new = lambda path: f'--- /dev/null\n+++ {path}\n@@ -0,0 +1 @@\n+x\n'
        for diff, cause in ((new('b/src/../../x.txt'), r'\.\.'), (new('/etc/x.txt'), 'absolute'), (new('b/.git/hooks/x'), r'\.git'),
                            ('diff --git a/src/l b/src/l\nnew file mode 120000\n--- /dev/null\n+++ b/src/l\n@@ -0,0 +1 @@\n+a.txt\n', 'symlink'),
                            ('diff --git a/a.txt b/a.txt\nold mode 100644\nnew mode 100755\n', 'mode change'),
                            ('diff --git a/a.txt b/a.txt\nindex 1111111..2222222 100644\nGIT binary patch\nliteral 1\nIc$@<O00001\n\n', 'binary')):
            self.reply(fenced(diff))
            self.failed('bad_patch', cause)

    def test_patch_that_does_not_apply_or_not_one_diff_block_is_bad_patch(self):
        self.need()
        self.approved()
        for answer, cause in ((fenced('--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-nine\n+two\n'), 'apply --check'),
                              ('No block here.', '0 diff blocks'), (fenced(CHANGE, CHANGE), '2 diff blocks')):
            self.reply(answer)
            self.failed('bad_patch', cause)

    def test_patch_is_never_kept_inside_the_project(self):
        self.need()
        with self.assertRaisesRegex(LedgerError, 'outside the project'):
            Ledger(self.root, self.root / 'inner-state')
        self.approved()
        self.reply(fenced(CHANGE))
        inside, link = self.root / 'kept-here', self.state / 'engine-role'     # a link under the state root that leads into the project
        inside.mkdir()
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(inside), str(link))
            self.addCleanup(os.rmdir, link)
        else:
            os.symlink(inside, link)
            self.addCleanup(os.unlink, link)
        self.refused('outside the repository')
        self.assertEqual(list(inside.iterdir()), [])

    def test_read_mode_stores_no_patch(self):
        self.need()
        self.approved()
        self.reply(fenced(CHANGE))
        code, out = self.ask(name='checker')
        self.assertEqual((code, out['status'], out['mode']), (0, 'ok', 'read'))
        self.assertNotIn('patch', out)
        self.assertNotIn('patch', self.returned()[-1]['host'])
        self.assertEqual(self.patches(), [])

    # ---- A: the rows ---------------------------------------------------------------------------------------------------------------------
    def test_rows_delegate_then_return_on_the_plan_anchor_task(self):
        self.need()
        self.approved()
        before = len(self.events())
        self.assertEqual(self.ask(name='checker')[0], 0)
        new = self.events()[before:]
        with self.ledger.transaction() as conn:
            anchor = plans.derive(self.ledger, conn, 'P1')['task_id']
        self.assertEqual([(task, kind, p['direction']) for task, kind, p in new],
                         [(anchor, 'hook.exchange', 'delegate'), (anchor, 'hook.exchange', 'return')])
        for _, _, payload in new:
            exchange.check({k: v for k, v in payload.items() if k != 'at'})

    def test_return_row_has_the_shared_shape(self):
        self.need()
        self.approved()
        self.reply(fenced(CHANGE))
        _, out = self.ask()
        row = self.returned()[-1]
        self.assertEqual((row['source'], row['direction'], row['to']['role'], row['from']),
                         ('engine_role', 'return', 'lead', {'role': 'subagent', 'id': 'coder', 'name': 'coder'}))
        self.assertEqual((row['vendor'], row['model']), (providers.reviewer_vendor('codex', 'm-test'), 'm-test'))
        self.assertEqual(row['host'], {'status': 'ok', 'engine': 'codex', 'mode': 'write', 'patch': out['patch']})
        self.assertRegex(row['host']['patch'], '^[0-9a-f]{64}$')
        self.assertEqual(row['label'], f'codex write ok patch {out["patch"][:12]}')
        self.assertEqual((row['spent'], row['unit']), (12, 'tokens'))
        self.ask(name='checker')
        row = self.returned()[-1]
        self.assertEqual((row['host'], row['label']), ({'status': 'ok', 'engine': 'codex', 'mode': 'read'}, 'codex read ok'))

    def test_delegate_carries_only_the_ask(self):
        self.need()
        self.approved()
        given = self.base / 'given.diff'
        given.write_bytes(b'DIFF-MARK-9119\n')
        self.assertEqual(self.ask('--files', 'b.txt', '--diff-file', str(given), name='checker', ask='ASK-TEXT')[0], 0)
        first = self.rows()[0]
        self.assertEqual((first['direction'], first['from']['role'], first['to'], first['text']),
                         ('delegate', 'lead', {'role': 'subagent', 'id': 'checker', 'name': 'checker'}, 'ASK-TEXT'))

    def test_rows_share_key_session_and_once_per_call_and_direction(self):
        module = self.need()
        self.approved()
        call_id = 'c' * 32
        with patch.object(module, 'new_call_id', return_value=call_id):
            self.ask(name='checker')
            self.ask(name='checker')
        self.assertEqual([(r['direction'], r['keys'], r['session']) for r in self.rows()],
                         [(d, [f'engine-role:{call_id}'], 'engine-role:P1') for d in ('delegate', 'return')])

    def test_long_report_kept_whole_by_sha_row_keeps_the_head(self):
        self.need()
        self.approved()
        answer = 'A line of the report.\n' * 450 + 'END-MARK-4242'
        self.reply(answer)
        self.assertEqual(self.ask(name='checker')[0], 0)
        row = self.returned()[-1]
        whole = Snapshots(self.ledger.state_root).read_blob(row['sha']).decode('utf-8')
        self.assertEqual(whole, exchange.masked_whole(answer))
        self.assertTrue(whole.endswith('END-MARK-4242'))
        self.assertEqual(row['text'], whole[:2000])
        self.assertFalse((self.state / 'engine-role').exists())

    def test_fake_key_is_masked_in_rows_whole_text_and_stdout(self):
        self.need()
        self.approved()
        key = 'sk-' + 'ant-' + FAKE_KEY
        filler = 'word of the report\n'
        text = f'start {key}\n' + filler * 262 + f'middle {key}\n' + filler * 184 + f'late {key}\n' + filler * 30
        self.assertGreater(len(text), 9000)
        self.reply(text)
        code, out = self.onecrew('engine-role', 'run', 'P1', '--role', 'checker', '--ask', 'look')
        self.assertEqual(code, 0, out)
        whole = Snapshots(self.ledger.state_root).read_blob(self.returned()[-1]['sha']).decode('utf-8')
        for held in (out, json.dumps(self.rows()), whole):
            self.assertNotIn(FAKE_KEY, held)

    # ---- A: failures ---------------------------------------------------------------------------------------------------------------------
    def test_quota_and_timeout_give_error_rows_and_exit_1(self):
        self.need()
        self.approved()
        self.mode('quota')
        self.failed('quota', 'usage limit')
        self.mode('sleep')
        self.failed('timeout', 'minutes', '--minutes', '0.02')

    def test_file_change_empty_answer_and_cli_failure_are_errors(self):
        self.need()
        self.approved()
        for mode, cause in (('filechange', 'file_change'), ('empty', 'no final message'), ('exit', 'exited with 3')):
            self.mode(mode)
            self.failed('error', cause, name='checker')

    def test_missing_cli_is_refused_before_any_row(self):
        self.need()
        self.approved()
        empty = self.base / 'empty'; empty.mkdir()
        with patch.dict(os.environ, {name: str(empty) for name in ('PATH', 'APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HOME')}):
            os.environ.pop(providers.CLI_ENV['codex'])
            self.refused('codex CLI .* was not found')

    def test_no_verdict_finding_or_milestone_event_is_written(self):
        self.need()
        self.approved()
        before = self.events()
        status = plans.show(self.ledger, 'P1')['status']
        self.reply(fenced(CHANGE))
        self.ask()
        self.reply('no block')
        self.ask()
        self.mode('exit')
        self.ask()
        after = self.events()
        self.assertEqual(after[:len(before)], before)
        self.assertEqual({kind for _, kind, _ in after[len(before):]}, {'hook.exchange'})
        self.assertEqual(len(after) - len(before), 6)
        self.assertEqual(plans.show(self.ledger, 'P1')['status'], status)

    def test_project_has_no_new_or_changed_file_after_runs(self):
        self.need()
        self.approved()
        head = self.git('rev-parse', 'HEAD')
        self.reply(fenced(CHANGE))
        self.assertEqual(self.ask()[0], 0)
        self.reply(fenced('--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-nine\n+two\n'))
        self.assertEqual(self.ask()[0], 1)
        self.mode('exit')
        self.assertEqual(self.ask()[0], 1)
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all'), '')
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)

    # ---- C: controls ---------------------------------------------------------------------------------------------------------------------
    def test_block_without_engine_is_byte_identical(self):
        raw = {'guide': 'G\n', 'roles': [role('front-end', None, 'claude-sonnet-5-5', ['Read', 'Edit']), role('tester')]}
        block = assignment.normalize(raw)
        self.assertEqual(json.dumps(block), json.dumps({'guide': 'G\n', 'roles': [
            {'name': 'front-end', 'description': 'Does front-end', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'You are front-end.'},
            {'name': 'tester', 'description': 'Does tester', 'prompt': 'You are tester.'}]}))
        self.assertEqual(assignment.summary_line(block),
                         'Phân công: hướng dẫn 2 ký tự; 2 vai: front-end (Read, Edit; claude-sonnet-5-5); tester (mọi công cụ; như lead).')
        self.assertEqual(assignment.summary_line(block, 'en'),
                         'Assignment: guide of 2 characters; 2 roles: front-end (Read, Edit; claude-sonnet-5-5); tester (all tools; as the lead).')
        listed = ('# subagents\n\n## front-end\n\n- description: Does front-end\n- tools: Read, Edit\n- model: claude-sonnet-5-5\n\nYou are front-end.\n\n'
                  '## tester\n\n- description: Does tester\n- tools: (mọi công cụ)\n- model: (như lead)\n\nYou are tester.\n')
        self.assertEqual(assignment.list_file(block), listed)
        views = assignment.view_files(block)
        self.assertEqual((views['CLAUDE.md'], views['subagents.md']), (b'G\n', listed.encode('utf-8')))
        self.assertEqual(views['SHA256SUMS'], ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                                                     for name, data in (('CLAUDE.md', b'G\n'), ('subagents.md', listed.encode('utf-8')))).encode())
        self.assertEqual(assignment.generated(block), {
            'CLAUDE.local.md': 'G\n',
            '.claude/agents/front-end.md': '---\nname: front-end\ndescription: Does front-end\ntools: Read, Edit\nmodel: claude-sonnet-5-5\n---\n\nYou are front-end.\n',
            '.claude/agents/tester.md': '---\nname: tester\ndescription: Does tester\n---\n\nYou are tester.\n'})

    def test_existing_groups_still_in_groups_in_order(self):
        base = ('plan', 'verdict', 'hook', 'init', 'doctor', 'owner', 'compat', 'findings', 'executor', 'parts', 'outcome', 'continue', 'context',
                'question', 'estimate', 'notifications', 'desktop', 'incident', 'lesson', 'issue', 'unknown', 'engine', 'wiki', 'support', 'track',
                'review', 'mau', 'sandbox')
        self.assertEqual(tuple(g for g in cli.GROUPS if g in base), base)

    def test_assignment_shipped_roles_unchanged(self):
        self.assertEqual([r['name'] for r in assignment.SHIPPED_ROLES], ['researcher', 'back-end', 'front-end', 'tester', 'reviewer'])


if __name__ == '__main__':
    unittest.main()
