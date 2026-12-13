"""PHANCONG part A: a contract may carry an `assignment` block (a guide, the roles of the lead's helpers, a model list), sealed by the revision
sha; OneCrew writes CLAUDE.md, subagents.md and .claude/agents/<name>.md from it and a view folder outside the repository the owner reads before
approving; `onecrew sandbox run` runs ONE lead session through a sandbox backend (refused without one), reads the lead's stream-json from outside,
records role changes and helper calls, holds the limits, and writes a final report and the Phân công block of the task page.

Fixture: the temporary git project and state root of tests/test_bonoi.py (its helpers are borrowed, its cases are not run again); the owner's
approval is the plan.approved row written straight into the temporary ledger, an acceptance the plan.accepted row (no owner verb is called, no
environment variable is removed). The sandbox is a FAKE backend given in Python that follows the pinned interface; the lead is a FAKE Python
process that prints a stream-json script this test writes (and writes the files that script says it wrote). No provider is called. A module only
the new code has is imported inside a case through need(), which fails BY ASSERTION when it is missing; every A case asserts first on what only
the new code has.
"""
import copy
import hashlib
import importlib
import inspect
import io
import json
import re
import shutil
import subprocess
import sys
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError, content_hash
from onecrew.v2 import active_plan, cli, contract as contracts, hook_cli, lint, plan as plans, report, tracking, tracking_text, tracking_web
from tests import test_bonoi as bonoi       # the module, not its class: a class imported by name would be run again here
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

# validate(sourced(plan_json(), decisions=[DECISION])): the sample contract names the python that runs the tests, so this sha
# depends on that python, as test_bonoi's PLAIN_SHA does; the control reuses that constant
PLAIN_SHA_BASE = bonoi.PLAIN_SHA
FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'phancong_stream_mau.jsonl'
GUIDE = '# Hướng dẫn của việc\nChỉ sửa a.txt. Câu riêng của hướng dẫn: ĐỌC-KỸ-7731.\n'
BLOCK = {'guide': GUIDE,
         'roles': [{'name': 'front-end', 'description': 'Sửa trang và chữ', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5',
                    'prompt': 'Bạn sửa trang. Lời riêng của vai: VAI-FE-4410.'},
                   {'name': 'tester', 'description': 'Viết và chạy test', 'tools': ['Read', 'Bash'], 'model': 'claude-haiku-5-5',
                    'prompt': 'Bạn viết test và chạy nó.'}],
         'models': ['claude-sonnet-5-5', 'claude-haiku-5-5']}
OWNED = ['a.txt', 'b.txt']
# The fake lead: argv[1] is a JSON script; each step prints a stream-json line ("<CWD>" -> its own folder), writes a file, or sleeps.
FAKE_LEAD = r'''
import json, os, sys, time
cwd = os.getcwd().replace('\\', '/')
def fill(value):
    if isinstance(value, str): return value.replace('<CWD>', cwd)
    if isinstance(value, list): return [fill(v) for v in value]
    if isinstance(value, dict): return {k: fill(v) for k, v in value.items()}
    return value
for step in json.load(open(sys.argv[1], encoding='utf-8')):
    if 'emit' in step: print(json.dumps(fill(step['emit']), ensure_ascii=False), flush=True)
    if 'file' in step:
        os.makedirs(os.path.dirname(os.path.join(cwd, step['file'])) or '.', exist_ok=True)
        open(os.path.join(cwd, step['file']), 'w', encoding='utf-8', newline='').write(step['text'])
    if 'sleep' in step: time.sleep(step['sleep'])
'''


# ---- the fake sandbox (the pinned interface) ---------------------------------------------------------------------------------------------

class FakeProcess:
    def __init__(self, proc):
        self.proc = proc

    def lines(self):
        for line in self.proc.stdout:
            yield line.rstrip('\r\n')

    def write(self, text):
        raise AssertionError('part A never writes to the lead')

    def stop(self):
        if self.proc.poll() is None: self.proc.kill()

    def wait(self, timeout):
        try:
            code = self.proc.wait(timeout)
        except subprocess.TimeoutExpired:
            return None
        self.proc.stdout.close()
        return code


class FakeSession:
    def __init__(self, owner, workdir, readonly):
        self.owner, self.workdir, self.readonly = owner, Path(workdir), dict(readonly)

    def launch(self, argv, env, limit_s):
        argv = [self.readonly[w[4:-1]].as_posix() if w.startswith('{ro:') else w for w in argv]
        self.owner.launched.append({'argv': argv, 'env': dict(env), 'limit_s': limit_s})
        proc = subprocess.Popen([sys.executable, '-c', FAKE_LEAD, str(self.owner.script)], cwd=str(self.workdir), stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, text=True, encoding='utf-8')
        return FakeProcess(proc)

    def fetch(self, into):
        shutil.copytree(self.workdir, into)

    def close(self):
        self.owner.closed += 1


class FakeBackend:
    def __init__(self, script=None, reason=None):
        self.script, self.reason, self.opened, self.launched, self.closed = script, reason, [], [], 0

    def available(self):
        return self.reason

    def open(self, workdir, readonly_files):
        self.opened.append((Path(workdir), dict(readonly_files)))
        return FakeSession(self, workdir, readonly_files)


# ---- stream-json lines as Claude Code 2.1.335 prints them (fixture phancong_stream_mau.jsonl) -------------------------------------------

STAMP = '2026-12-08T10:00:{:02d}.000Z'


def init():
    return {'emit': {'type': 'system', 'subtype': 'init', 'session_id': 's1', 'model': 'claude-opus-5-5', 'cwd': '<CWD>'}}


def assistant(n, content, usage=None, parent=None):
    return {'emit': {'type': 'assistant', 'parent_tool_use_id': parent, 'timestamp': STAMP.format(n % 60),
                     'message': {'id': f'msg_{n}', 'role': 'assistant', 'content': content, 'usage': usage or {'input_tokens': 2, 'output_tokens': 3}}}}


def tool_result(n, tool, text='ok', error=False, result=None):
    line = {'type': 'user', 'parent_tool_use_id': None, 'timestamp': STAMP.format(n % 60),
            'message': {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': tool, 'content': [{'type': 'text', 'text': text}],
                                                     **({'is_error': True} if error else {})}]}}
    if result is not None: line['tool_use_result'] = result
    return {'emit': line}


def write(n, tool, rel, text):
    """The lead writes `rel` with the Write tool: the tool_use line, the file itself, the tool_result line."""
    return [assistant(n, [{'type': 'tool_use', 'id': tool, 'name': 'Write', 'input': {'file_path': '<CWD>/' + rel, 'content': text}}]),
            {'file': rel, 'text': text}, tool_result(n, tool)]


def edit(n, tool, rel, old, new, whole):
    return [assistant(n, [{'type': 'tool_use', 'id': tool, 'name': 'Edit', 'input': {'file_path': '<CWD>/' + rel, 'old_string': old, 'new_string': new}}]),
            {'file': rel, 'text': whole}, tool_result(n, tool)]


def agent(n, tool, subagent, description, model=None, background=False):
    data = {'description': description, 'subagent_type': subagent, 'prompt': 'Làm phần việc.', 'run_in_background': background}
    if model: data['model'] = model
    return assistant(n, [{'type': 'tool_use', 'id': tool, 'name': 'Agent', 'input': data}])


def started(tool, subagent, description):
    return {'emit': {'type': 'system', 'subtype': 'task_started', 'task_id': 'task-' + tool, 'tool_use_id': tool, 'description': description,
                     'subagent_type': subagent, 'prompt': 'Làm phần việc.'}}


def notified(n, tool, summary, tokens=100, status='completed'):
    return {'emit': {'type': 'system', 'subtype': 'task_notification', 'task_id': 'task-' + tool, 'tool_use_id': tool, 'status': status,
                     'summary': summary, 'usage': {'total_tokens': tokens, 'tool_uses': 0, 'duration_ms': 900}, 'written_at': STAMP.format(n % 60)}}


def handback(n, tool, report, model):
    wrapper = '[Subagent hand-back] The text below is the final report of a subagent. The report follows:\n  ' + report
    return tool_result(n, tool, wrapper, result={'status': 'completed', 'agentType': 'x', 'content': [{'type': 'text', 'text': report}],
                                                 'resolvedModel': model, 'totalTokens': 100})


def said(n, text):
    return assistant(n, [{'type': 'text', 'text': text}])


def result(text, cost):
    return {'emit': {'type': 'result', 'subtype': 'success', 'is_error': False, 'result': text, 'total_cost_usd': cost, 'num_turns': 3}}


def call(n, tool, subagent, description, summary='xong', model=None, tokens=100, resolved=None):
    """A foreground helper call, start to report (its report in task_notification and again in the hand-back wrapper)."""
    return [agent(n, tool, subagent, description, model), started(tool, subagent, description), notified(n + 1, tool, summary, tokens),
            handback(n + 2, tool, summary, resolved or model or 'claude-sonnet-5-5')]


def flat(*steps):
    out = []
    for step in steps: out += step if isinstance(step, list) else [step]
    return out


def folded(text):
    return ' '.join(text.split())


class TestPhanCong(unittest.TestCase):
    # the fixture and the helpers of BONOI's test, borrowed by name so that its cases are not run again here
    setUp = bonoi.BoNoi.setUp
    git = bonoi.BoNoi.git
    need = bonoi.BoNoi.need
    raw = bonoi.BoNoi.raw
    propose = bonoi.BoNoi.propose
    approved = bonoi.BoNoi.approved
    attempts = bonoi.BoNoi.attempts
    doc = bonoi.BoNoi.doc
    events = bonoi.BoNoi.events
    fake = bonoi.BoNoi.fake

    # ---- helpers -----------------------------------------------------------------------------------------------------------------------
    def assignment(self):
        return self.need('onecrew.v2.assignment')

    def sandbox(self):
        return self.need('onecrew.v2.sandbox_run')

    def block_raw(self, block=None, owned=None):
        value = sourced(plan_json(), decisions=[DECISION])
        value['assignment'] = copy.deepcopy(BLOCK if block is None else block)
        value['scope'] = {'owned': list(owned or OWNED)}
        return value

    def lint_check(self, raw):
        return lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, AUTHOR)

    def approve_row(self, name='P1', block=None, owned=None):
        """Propose a contract with an assignment block and write the row plan.approve writes after the owner's approval in a terminal."""
        self.propose(self.block_raw(block, owned), name)
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.approved', {
                'plan': name, 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'], 'by': 'owner',
                'reference': 'fixture: approved in the owner terminal', 'ticked': [], 'chosen': None, 'base_artifact': None})

    def accept_row(self, name='P1'):
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.accepted', {
                'plan': name, 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'], 'by': 'owner',
                'reference': 'fixture: accepted in the owner terminal', 'artifact_sha': '0' * 39 + '1', 'receipts': {}})

    def drive(self, steps, name='P1', minutes=None, backend=None):
        """Run the fake lead's script through the fake backend; returns (finished record, backend)."""
        sandbox = self.sandbox()
        script = self.base / f'script-{name}-{len(list(self.base.glob("script-*")))}.json'
        script.write_text(json.dumps(steps, ensure_ascii=False), encoding='utf-8')
        backend = backend or FakeBackend(script)
        backend.script = script
        return sandbox.run(self.ledger, name, backend, minutes=minutes), backend

    def rows(self, kind=None, name='P1'):
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
            return [(r['kind'], json.loads(r['payload'])) for r in conn.execute('SELECT kind, payload FROM events WHERE task_id=? ORDER BY seq', (task,))
                    if kind is None or r['kind'] == kind]

    def of(self, kind, name='P1'):
        return [p for _, p in self.rows(kind, name)]

    def count_rows(self):
        with self.ledger.transaction() as conn:
            return tuple(conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ('events', 'tasks', 'requests'))

    def commit(self, files):
        for rel, text in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'more')

    # ---- A: the block ------------------------------------------------------------------------------------------------------------------
    def test_assignment_is_validated_and_sealed(self):
        self.assignment()
        kept = contracts.validate(self.block_raw())['assignment']
        self.assertEqual(kept['guide'], GUIDE)
        self.assertEqual([(r['name'], r['tools'], r['model']) for r in kept['roles']],
                         [('front-end', ['Read', 'Edit'], 'claude-sonnet-5-5'), ('tester', ['Read', 'Bash'], 'claude-haiku-5-5')])
        sha = content_hash(contracts.validate(self.block_raw()))
        guide = copy.deepcopy(BLOCK); guide['guide'] = GUIDE.replace('7731', '7732')
        prompt = copy.deepcopy(BLOCK); prompt['roles'][0]['prompt'] = prompt['roles'][0]['prompt'].replace('4410', '4411')
        self.assertNotEqual(content_hash(contracts.validate(self.block_raw(guide))), sha, 'one character of the guide changes the sha')
        self.assertNotEqual(content_hash(contracts.validate(self.block_raw(prompt))), sha, 'one character of a role prompt changes the sha')
        shown = self.propose(self.block_raw())
        self.assertEqual(shown['revisions'][-1]['sha'] if isinstance(shown.get('revisions'), list) else plans.show(self.ledger, 'P1')['sha'], sha)
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        self.assertEqual(plans.load(self.ledger, state, 1)[0]['assignment']['guide'], GUIDE, 'the text is inside the sealed revision')
        long = copy.deepcopy(BLOCK); long['guide'] = 'x' * 6001
        self.assertIn('assignment', contracts.validate(self.block_raw(long)), 'a long guide is kept, not refused')
        reasons, warnings = self.lint_check(self.block_raw(long))
        self.assertEqual(reasons, [])
        self.assertIn('assignment_guide_long', [code for code, _ in warnings])
        self.assertNotIn('assignment_guide_long', [code for code, _ in self.lint_check(self.block_raw())[1]])

    def test_bad_assignment_is_refused(self):
        self.assignment()
        cases = [({'extra': 1}, 'assignment: unknown key extra'),
                 ({'roles': [BLOCK['roles'][0], dict(BLOCK['roles'][0])]}, 'assignment.roles: duplicate role name front-end'),
                 ({'roles': [dict(BLOCK['roles'][0], name='Front_End')]}, 'assignment.roles[0].name'),
                 ({'roles': [{k: v for k, v in BLOCK['roles'][0].items() if k != 'prompt'}]}, 'assignment.roles[front-end].prompt'),
                 ({'roles': [dict(BLOCK['roles'][0], model='claude-opus-5-5')]}, 'assignment.roles[front-end].model')]
        for change, field in cases:
            bad = dict(copy.deepcopy(BLOCK), **change)
            with self.subTest(field=field):
                with self.assertRaises(LedgerError) as caught:
                    contracts.validate(self.block_raw(bad))
                self.assertIn(field, str(caught.exception))
                self.assertIn(field.split(':')[0].split('[')[0], dict(lint.lint(lint.ReadOnlyLedger(self.root, self.ledger.state_root), self.block_raw(bad), AUTHOR))['schema'])
        with self.assertRaises(LedgerError):
            plans.propose(self.ledger, 'P1', self.block_raw(dict(copy.deepcopy(BLOCK), extra=1)), AUTHOR)
        self.assertFalse((self.ledger.state_root / 'assignment').exists(), 'a refused block writes no view folder')

    def test_files_generated_verbatim(self):
        asg = self.assignment()
        block = contracts.validate(self.block_raw())['assignment']
        view = asg.view_files(block)
        self.assertEqual(view['CLAUDE.md'].decode('utf-8'), GUIDE)
        listing = view['subagents.md'].decode('utf-8')
        for role in BLOCK['roles']:
            for value in (role['name'], role['description'], ', '.join(role['tools']), role['model'], role['prompt']):
                self.assertIn(value, listing)
        files = asg.generated(block)
        self.assertEqual(files['CLAUDE.local.md'], GUIDE)
        text = files['.claude/agents/front-end.md']
        head, body = re.match(r'---\n(.*?)\n---\n\n(.*)\Z', text, re.S).groups()
        fields = dict(line.split(': ', 1) for line in head.splitlines())
        self.assertEqual(fields, {'name': 'front-end', 'description': 'Sửa trang và chữ', 'tools': 'Read, Edit', 'model': 'claude-sonnet-5-5'})
        self.assertEqual(body, BLOCK['roles'][0]['prompt'] + '\n')
        self.assertEqual(sorted(files), ['.claude/agents/front-end.md', '.claude/agents/tester.md', 'CLAUDE.local.md'])
        for description in ('null', 'true', '123', ', rồi test', 'a: b # c', 'dòng tách', '- gạch'):          # each reads back as the same string
            role = dict(BLOCK['roles'][0], name='null' if description == 'null' else 'front-end', description=description)
            text = asg.role_file(role)
            fields, body = asg.parse_role_file(text)
            self.assertEqual((fields['name'], fields['description'], body), (role['name'], description, role['prompt'] + '\n'), text)
            head = text.split('---')[1]
            self.assertNotIn(' ', head, 'a line separator never reaches the frontmatter raw')
            if description in ('null', 'true', '123'): self.assertIn(f'description: "{description}"', head)

    # ---- A: the view folder and the card -----------------------------------------------------------------------------------------------
    def test_view_folder_written_on_propose(self):
        self.assignment()
        shown = self.propose(self.block_raw())
        folder = self.ledger.state_root / 'assignment' / self.ledger.project_id / 'P1' / 'r1'
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['CLAUDE.md', 'SHA256SUMS', 'subagents.md'])
        self.assertEqual(Path(shown['assignment_view']['folder']).resolve(), folder.resolve())
        self.assertFalse(folder.resolve().is_relative_to(self.root.resolve()), 'outside the repository')
        sums = dict(reversed(line.split('  ', 1)) for line in (folder / 'SHA256SUMS').read_text(encoding='utf-8').splitlines())
        self.assertEqual(sums, {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in ('CLAUDE.md', 'subagents.md')})
        self.assertEqual((folder / 'CLAUDE.md').read_bytes(), GUIDE.encode('utf-8'))
        changed = copy.deepcopy(BLOCK); changed['guide'] = GUIDE + 'Thêm một dòng.\n'
        plans.amend(self.ledger, 'P1', self.block_raw(changed), 'one more line', AUTHOR)
        self.assertEqual((self.ledger.state_root / 'assignment' / self.ledger.project_id / 'P1' / 'r2' / 'CLAUDE.md').read_bytes(), changed['guide'].encode('utf-8'))
        self.assertEqual((folder / 'CLAUDE.md').read_bytes(), GUIDE.encode('utf-8'), 'revision 1 keeps its own folder')

    def test_owner_card_shows_summary_and_view_path(self):
        self.assignment()
        self.propose(self.block_raw())
        folder = self.ledger.state_root / 'assignment' / self.ledger.project_id / 'P1' / 'r1'
        card = folded(report.render_present(self.ledger.state_root, 'P1'))
        self.assertIn(f'Phân công: hướng dẫn {len(GUIDE)} ký tự; 2 vai: front-end (Read, Edit; claude-sonnet-5-5); tester (Read, Bash; claude-haiku-5-5).', card)
        self.assertIn(''.join(str(folder).split()), card.replace(' ', ''))
        for name in ('CLAUDE.md', 'subagents.md'):
            self.assertIn(f'{name}: sha256 {hashlib.sha256((folder / name).read_bytes()).hexdigest()}', card)
        self.assertNotIn('ĐỌC-KỸ-7731', card, 'the card never prints the guide')
        self.assertNotIn('VAI-FE-4410', card, 'nor a role prompt')
        shutil.rmtree(self.ledger.state_root / 'assignment')
        report.render_present(self.ledger.state_root, 'P1')
        self.assertEqual((folder / 'CLAUDE.md').read_bytes(), GUIDE.encode('utf-8'), 'a removed folder is written again')
        card = next(n for n in tracking.detail(self.ledger.state_root, 'P1', comparison=False)['needs_user'] if n['kind'] == 'approve')
        self.assertTrue(any(line.startswith('Phân công: hướng dẫn') for line in card['goal_history_lines']))

    def test_approve_refuses_changed_view(self):
        self.assignment()
        self.assertTrue(hasattr(plans, 'check_assignment_view'), 'owner approve checks the view folder first')
        self.propose(self.block_raw())
        plans.check_assignment_view(self.ledger, 'P1', None)                                    # the folder as written: no refusal
        folder = self.ledger.state_root / 'assignment' / self.ledger.project_id / 'P1' / 'r1'
        data = bytearray((folder / 'CLAUDE.md').read_bytes()); data[0] ^= 1
        (folder / 'CLAUDE.md').write_bytes(bytes(data))
        before = self.count_rows()
        with self.assertRaises(LedgerError) as caught:
            plans.check_assignment_view(self.ledger, 'P1', None)
        self.assertIn('assignment_view_mismatch', str(caught.exception))
        self.assertEqual(self.count_rows(), before)
        self.assertEqual(self.of('plan.approved'), [], 'no approval row')
        source = inspect.getsource(plans.approve)
        self.assertLess(source.index('check_assignment_view('), source.index('require_owner('), 'checked before anything else of approve')
        (folder / 'CLAUDE.md').unlink()
        with self.assertRaises(LedgerError) as caught:
            plans.check_assignment_view(self.ledger, 'P1', 1)
        self.assertIn('assignment_view_mismatch', str(caught.exception), 'a missing file is a mismatch too')

    # ---- A: refusals before the lead starts --------------------------------------------------------------------------------------------
    def test_sandbox_run_refuses_without_sandbox(self):
        sandbox = self.sandbox()
        self.approve_row()
        where = ['--project', str(self.root), '--state-root', str(self.ledger.state_root)]
        refusing = FakeBackend(reason='no container engine on this machine')
        sandbox.register_backend('phancongthu', lambda: refusing)
        self.addCleanup(sandbox.REGISTRY.pop, 'phancongthu', None)
        for extra, said_text in (([], 'no --backend'), (['--backend', 'khongcoday'], 'khongcoday'), (['--backend', 'phancongthu'], 'no container engine')):
            with self.subTest(extra=extra), patch('sys.stderr', new=io.StringIO()) as err, patch('sys.stdout', new=io.StringIO()):
                code = cli.main([*where, 'sandbox', 'run', 'P1', *extra])
            self.assertNotEqual(code, 0)
            self.assertIn('sandbox_unavailable: ', err.getvalue())
            self.assertIn(said_text, err.getvalue())
        self.assertEqual((refusing.opened, refusing.launched), ([], []), 'no process started')
        self.assertFalse((self.ledger.state_root / 'sandbox').exists(), 'no worktree copy')
        self.assertEqual(self.of('sandbox.started'), [])
        good = FakeBackend()
        sandbox.register_backend('phancongtot', lambda: good)
        self.addCleanup(sandbox.REGISTRY.pop, 'phancongtot', None)
        with patch('sys.stdout', new=io.StringIO()) as out, patch('sys.stderr', new=io.StringIO()):
            code = cli.main([*where, 'sandbox', 'run', 'Nobody', '--backend', 'phancongtot'])
        self.assertEqual(code, 2)
        self.assertIn('error', json.loads(out.getvalue()))
        self.assertEqual((good.opened, good.launched), ([], []))

    def test_sandbox_run_refuses_tracked_lead_files(self):
        self.sandbox()
        for name, tracked in (('P1', 'CLAUDE.local.md'), ('P2', 'doi-vai.md')):
            with self.subTest(file=tracked):
                self.commit({tracked: 'của repo\n'})
                self.approve_row(name)
                backend = FakeBackend()
                with self.assertRaises(LedgerError) as caught:
                    self.drive([init()], name, backend=backend)
                self.assertIn('sandbox_tracked_lead_file', str(caught.exception))
                self.assertIn(tracked, str(caught.exception))
                self.assertEqual(backend.opened, [], 'refused before the lead starts')
                self.git('rm', '-q', tracked)
                self.git('commit', '-q', '-m', 'drop')

    # ---- A: the run ----------------------------------------------------------------------------------------------------------------------
    def test_lead_files_kept_out_of_diff(self):
        self.sandbox()
        self.commit({'CLAUDE.md': 'repo guide\n', '.claude/agents/old.md': '---\nname: old\n---\n\nold role\n'})
        steps = flat(init(), write(1, 'w1', 'CLAUDE.local.md', GUIDE + 'Sửa thêm.\n'), write(2, 'w2', 'doi-vai.md', '## vai moi\nlý do: cần\nviệc mới\n'),
                     write(3, 'w3', '.claude/agents/new.md', '---\nname: new\n---\n\nnew\n'), write(4, 'w4', 'a.txt', 'two\n'),
                     write(5, 'w5', 'CLAUDE.md', 'repo guide, edited\n'), write(6, 'w6', '.claude/agents/old.md', '---\nname: old\n---\n\nold role, edited\n'),
                     result('xong', 0.01))
        self.approve_row('P1', owned=['a.txt', 'CLAUDE.md', '.claude/agents/old.md'])
        done, _ = self.drive(steps, 'P1')
        self.assertEqual(done['changed'], ['.claude/agents/old.md', 'CLAUDE.md', 'a.txt'], 'the repo CLAUDE.md and a tracked role file are in the diff')
        self.assertEqual((done['outside'], done['state'], done['applied']), ([], 'done', True))
        self.assertEqual((self.root / 'a.txt').read_text(encoding='utf-8'), 'two\n')
        for lead in ('CLAUDE.local.md', 'doi-vai.md', '.claude/agents/new.md'):
            self.assertFalse((self.root / lead).exists(), f'{lead} never reaches the project')
        patch_text = (Path(done['folder']) / 'changes.patch').read_text(encoding='utf-8')
        self.assertNotIn('CLAUDE.local.md', patch_text)
        self.assertNotIn('doi-vai.md', patch_text)
        self.git('checkout', '-q', '--', '.')
        self.approve_row('P2')                                                       # the same writes under a scope of a.txt, b.txt only
        done, _ = self.drive(steps, 'P2')
        self.assertEqual(done['outside'], ['.claude/agents/old.md', 'CLAUDE.md'], 'lead files are never outside_scope')
        self.assertEqual((done['state'], done['applied']), ('outside_scope', False))

    def test_stream_role_write_becomes_event(self):
        asg = self.assignment()
        start = asg.generated(contracts.validate(self.block_raw())['assignment'])['.claude/agents/front-end.md']
        edited = start.replace('VAI-FE-4410', 'VAI-FE-9999')
        steps = flat(init(), write(1, 'w1', 'doi-vai.md', '## vai back-end-2\nlý do: cần API\nlàm API\n'),
                     edit(2, 'w2', '.claude/agents/front-end.md', 'VAI-FE-4410', 'VAI-FE-9999', edited),
                     write(3, 'w3', 'CLAUDE.local.md', GUIDE + 'Dòng mới.\n'),
                     assistant(4, [{'type': 'tool_use', 'id': 'w4', 'name': 'Write', 'input': {'file_path': '<CWD>/.claude/agents/x.md', 'content': 'x'}}]),
                     tool_result(4, 'w4', 'permission denied', error=True),
                     assistant(5, [{'type': 'tool_use', 'id': 'h1', 'name': 'Write', 'input': {'file_path': '<CWD>/doi-vai.md', 'content': 'của trợ lý'}}], parent='c0'),
                     {'emit': dict(tool_result(5, 'h1')['emit'], parent_tool_use_id='c0')},          # a helper's own write is not the lead's
                     call(5, 'c1', 'tester', 'Chạy test của a.txt'), result('xong', 0.02))
        self.approve_row()
        self.drive(steps)
        changed = self.of('assignment.changed')
        self.assertEqual([c['file'] for c in changed], ['doi-vai.md', '.claude/agents/front-end.md', 'CLAUDE.local.md'], 'a refused write is no change')
        self.assertEqual((changed[0]['before'], changed[0]['after']), (None, '## vai back-end-2\nlý do: cần API\nlàm API\n'))
        self.assertEqual((changed[1]['before'], changed[1]['after']), (start, edited))
        self.assertEqual((changed[2]['before'], changed[2]['after']), (GUIDE, GUIDE + 'Dòng mới.\n'))
        self.assertTrue(all(c['time'] and c['at'] for c in changed), 'each change has its time')
        calls = self.of('assignment.call')
        self.assertEqual([(c['call'], c['role'], c['model'], c['description']) for c in calls], [('c1', 'tester', 'claude-haiku-5-5', 'Chạy test của a.txt')])

    def test_snapshots_and_diff_recorded(self):
        self.assignment()
        changes = '## vai back-end-2\nlý do: cần người làm API\nmodel: claude-sonnet-5-5\nBạn làm API.\n\n## vai tester\nmodel: claude-sonnet-5-5\nBạn viết test kỹ hơn.\n'
        self.approve_row()
        done, _ = self.drive(flat(init(), write(1, 'w1', 'doi-vai.md', changes), result('xong', 0.01)))
        snaps = {s['which']: s for s in self.of('assignment.snapshot')}
        self.assertEqual(snaps['start']['files']['CLAUDE.local.md'], {'sha': hashlib.sha256(GUIDE.encode('utf-8')).hexdigest(), 'text': GUIDE})
        self.assertEqual(sorted(r['name'] for r in snaps['start']['roles']), ['front-end', 'tester'])
        self.assertNotIn('doi-vai.md', snaps['start']['files'])
        self.assertEqual(snaps['end']['files']['doi-vai.md']['text'], changes, 'doi-vai.md copied into the ledger')
        self.assertEqual(sorted(r['name'] for r in snaps['end']['roles']), ['back-end-2', 'front-end', 'tester'])
        diff = {(c['kind'], c['name']): c for c in snaps['end']['diff']}
        self.assertEqual(diff[('added', 'back-end-2')]['reason'], 'cần người làm API')
        self.assertIsNone(diff[('edited', 'tester')]['reason'])
        self.assertEqual((diff[('edited', 'tester')]['model_before'], diff[('edited', 'tester')]['model_after']), ('claude-haiku-5-5', 'claude-sonnet-5-5'))
        text = report.render_assignment(self.ledger.state_root, 'P1')
        self.assertIn('sửa vai tester (doi-vai.md): không ghi lý do', text, 'a change with no reason line is reported as such')
        self.assertIn('thêm vai back-end-2 (doi-vai.md): lý do «cần người làm API»', text)

    def test_hard_limits_stop_the_run(self):
        self.sandbox()
        # time: the lead sleeps far past the limit
        self.approve_row('P1')
        began = time.monotonic()
        done, backend = self.drive(flat(init(), said(1, 'bắt đầu'), {'sleep': 60}, result('không tới', 0.5)), 'P1', minutes=0.03)
        self.assertLess(time.monotonic() - began, 40, 'the lead process was stopped')
        self.assertEqual((done['state'], done['limit']['limit']), ('stopped', 'time'))
        self.assertAlmostEqual(backend.launched[0]['limit_s'], 1.8)
        self.assertIn('Trần đã chạm: thời gian', report.render_assignment(self.ledger.state_root, 'P1'))
        # usage: the stream counts more tokens than the ceiling; what came after is not recorded
        usage = dict(copy.deepcopy(BLOCK), max_tokens=1000, max_usd=2)
        self.approve_row('P2', usage)
        done, backend = self.drive(flat(init(), call(1, 'c1', 'tester', 'test'), assistant(5, [{'type': 'text', 'text': 'nhiều'}], {'input_tokens': 5000, 'output_tokens': 10}),
                                        call(6, 'c2', 'front-end', 'không được ghi'), result('không tới', 0.5)), 'P2')
        self.assertEqual((done['state'], done['limit']['limit']), ('stopped', 'usage'))
        self.assertEqual([c['call'] for c in self.of('assignment.call', 'P2')], ['c1'], 'the part done is reported, nothing after the stop')
        self.assertEqual(backend.launched[0]['argv'][backend.launched[0]['argv'].index('--max-budget-usd') + 1], '2')
        self.assertIn('Trần đã chạm: hạn mức', report.render_assignment(self.ledger.state_root, 'P2'))
        # model: a helper asks for a model outside the list
        self.approve_row('P3')
        done, _ = self.drive(flat(init(), call(1, 'c1', 'tester', 'test'), agent(5, 'c2', 'general-purpose', 'vai dat: x', model='claude-opus-5-5'),
                                  started('c2', 'general-purpose', 'vai dat: x'), {'sleep': 60}, result('không tới', 0.5)), 'P3')
        self.assertEqual((done['state'], done['limit']['limit']), ('stopped', 'model'))
        self.assertIn('claude-opus-5-5', done['limit']['detail'])
        self.assertEqual([(c['call'], c['status']) for c in self.of('assignment.call_done', 'P3')], [('c1', 'completed'), ('c2', 'no_report')])
        self.assertEqual([p['limit'] for p in self.of('sandbox.limit', 'P3')], ['model'])
        self.assertIn('Trần đã chạm: model', report.render_assignment(self.ledger.state_root, 'P3'))

    def test_final_report_roles_and_models(self):
        self.sandbox()
        self.approve_row()
        steps = flat(init(), write(1, 'w1', 'doi-vai.md', '## vai back-end-2\nlý do: cần API\nmodel: claude-sonnet-5-5\nlàm API\n\n## vai tester\nlý do: cần mạnh hơn\nmodel: claude-sonnet-5-5\nviết test\n'),
                     call(2, 'c1', 'tester', 'chạy test'), call(6, 'c2', 'general-purpose', 'vai tester: chạy test lần 2', model='claude-sonnet-5-5'),
                     call(10, 'c3', 'general-purpose', 'vai back-end-2: sửa API', model='claude-sonnet-5-5'),
                     call(14, 'c4', 'general-purpose', 'Tìm chỗ lỗi', resolved='claude-sonnet-5-5'),
                     said(18, 'Đã xong.'), result('Đã xong: sửa API, chạy test.', 0.1234))
        self.run_and_check_report(steps)

    def run_and_check_report(self, steps):
        self.drive(steps)
        vi = report.render_assignment(self.ledger.state_root, 'P1')
        self.assertIn('Chi phí (result cuối, cộng dồn): 0.1234 USD', vi)
        for line in ('  - tester: 2 lần; model: claude-haiku-5-5, claude-sonnet-5-5', '  - back-end-2: 1 lần; model: claude-sonnet-5-5',
                     '  - trợ lý chung: 1 lần; model: claude-sonnet-5-5', '    mô tả: Tìm chỗ lỗi', '  - tester: claude-haiku-5-5 → claude-haiku-5-5, claude-sonnet-5-5',
                     'Lời cuối của lead: «Đã xong: sửa API, chạy test.»',
                     '  - thêm vai back-end-2 (doi-vai.md): lý do «cần API»; model claude-sonnet-5-5', '  - sửa vai tester (doi-vai.md): lý do «cần mạnh hơn»; model claude-haiku-5-5 → claude-sonnet-5-5'):
            self.assertIn(line, vi.splitlines())
        self.assertLess(vi.index('back-end-2: 1 lần'), vi.index('trợ lý chung: 1 lần'), 'the unnamed helpers are counted apart, last')
        en = report.render_assignment(self.ledger.state_root, 'P1', lang='en')
        for line in ('  - general helper: 1 calls; model: claude-sonnet-5-5', "The lead's last text: «Đã xong: sửa API, chạy test.»",
                     '  - role back-end-2 added (doi-vai.md): reason «cần API»; model claude-sonnet-5-5'):
            self.assertIn(line, en.splitlines())
        folder = Path(self.of('sandbox.finished')[0]['plan'] and self.of('sandbox.started')[0]['folder'])
        self.assertEqual((folder / 'report.vi.md').read_text(encoding='utf-8'), vi, 'the run wrote the same report beside its copy')

    def test_task_page_shows_assignment(self):
        self.sandbox()
        self.approve_row()
        steps = flat(init(), write(1, 'w1', 'doi-vai.md', '## vai back-end-2\nlý do: cần <b>API</b>\n<script>alert(1)</script>\n'),
                     call(2, 'c1', 'general-purpose', 'vai back-end-2: <i>sửa</i> API', model='claude-sonnet-5-5'),
                     call(6, 'c2', 'tester', 'chạy test'), result('Xong <img src=x onerror=alert(2)>', 0.01))
        self.drive(steps)
        block = tracking.detail(self.ledger.state_root, 'P1', comparison=False)['assignment']['html']
        for text in ('<h3>Phân công</h3>', 'Bộ ban đầu (bạn đã duyệt)', '<b>front-end</b>', 'Các lần đổi (theo thời gian) (1)', '<code>doi-vai.md</code>',
                     'Bộ cuối', '<b>back-end-2</b>', 'Số lần gọi theo vai', '<b>tester</b>: 1 lần', 'thêm vai <b>back-end-2</b>'):
            self.assertIn(text, block)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', block)
        self.assertIn('&lt;img src=x onerror=alert(2)&gt;', block)
        for raw_text in ('<script>alert', '<img src=x', '<b>API</b>'):
            self.assertNotIn(raw_text, block, 'recorded text is HTML-escaped')
        self.assertLess(block.index('Bộ ban đầu'), block.index('Các lần đổi'))
        self.assertLess(block.index('Các lần đổi'), block.index('Bộ cuối'))
        with tracking_text.use('en'):
            english = tracking.detail(self.ledger.state_root, 'P1', comparison=False)['assignment']['html']
        for text in ('<h3>Assignment</h3>', 'Start set (you approved it)', 'End set', 'Calls per role', '<b>tester</b>: 1 calls'):
            self.assertIn(text, english)
        self.assertIn('d.assignment.html', tracking_web.PAGE, 'the task page shows the block')

    def test_accept_keeps_template(self):
        sandbox = self.sandbox()
        asg = self.assignment()
        edited = asg.generated(contracts.validate(self.block_raw())['assignment'])['.claude/agents/front-end.md'].replace('VAI-FE-4410', 'VAI-FE-5555')
        steps = flat(init(), write(1, 'w1', 'doi-vai.md', '## vai back-end-2\nlý do: cần API\nmodel: claude-sonnet-5-5\nBạn làm API.\n'),
                     write(2, 'w2', '.claude/agents/front-end.md', edited), result('xong', 0.01))
        self.approve_row('P1')
        self.drive(steps, 'P1')
        with self.assertRaises(LedgerError):
            sandbox.keep_template(self.ledger, 'P1', 'yes')                          # asked at acceptance only
        self.accept_row('P1')
        path = asg.template_path(self.ledger.state_root, self.ledger.project_id)
        self.assertEqual(sandbox.keep_template(self.ledger, 'P1', 'no')['kept'], False)
        self.assertFalse(path.exists(), 'no: nothing stored')
        kept = sandbox.keep_template(self.ledger, 'P1', 'yes')
        self.assertTrue(path.resolve().is_relative_to(self.ledger.state_root.resolve()))
        block = json.loads(path.read_text(encoding='utf-8'))['block']
        roles = {r['name']: r for r in block['roles']}
        self.assertEqual(sorted(roles), ['back-end-2', 'front-end', 'tester'])
        self.assertIn('VAI-FE-5555', roles['front-end']['prompt'], 'the approved roles with their edits')
        self.assertEqual((roles['back-end-2']['prompt'], roles['back-end-2']['model']), ('Bạn làm API.', 'claude-sonnet-5-5'))
        self.assertEqual(kept['roles'], sorted(roles))
        offered = self.propose(sourced(plan_json(), decisions=[DECISION]), 'P2')
        self.assertEqual(Path(offered['assignment_template']['file']).resolve(), path.resolve(), 'the next contract of this repo is offered it')
        contracts.validate(dict(sourced(plan_json(), decisions=[DECISION]), assignment=block))      # a template is a valid block to approve again
        # a later run of an approved contract starts from the approved set, never from doi-vai.md
        self.approve_row('P3')
        self.drive(steps, 'P3')
        self.drive(flat(init(), result('lần hai', 0.01)), 'P3')
        starts = [s for s in self.of('assignment.snapshot', 'P3') if s['which'] == 'start']
        self.assertEqual(len(starts), 2)
        self.assertEqual(starts[0]['files'], starts[1]['files'])
        self.assertNotIn('doi-vai.md', starts[1]['files'])
        self.assertNotIn('back-end-2', [r['name'] for r in starts[1]['roles']])
        self.assertFalse((self.root / 'doi-vai.md').exists())
        self.assertFalse((self.root / '.claude' / 'agents').exists(), 'OneCrew never copies doi-vai.md into .claude/agents')

    # ---- A: names of roles -----------------------------------------------------------------------------------------------------------
    def test_lint_warns_non_role_name(self):
        self.assignment()
        block = copy.deepcopy(BLOCK)
        block['roles'] += [dict(BLOCK['roles'][1], name='agent1'), dict(BLOCK['roles'][1], name='local-04573449')]
        reasons, warnings = self.lint_check(self.block_raw(block))
        self.assertEqual(reasons, [])
        named = [text for code, text in warnings if code == 'assignment_role_name']
        self.assertEqual(len(named), 2)
        self.assertTrue(any('agent1' in t for t in named) and any('local-04573449' in t for t in named))
        self.assertFalse(any('roles[front-end]' in t or 'roles[tester]' in t for t in named), 'front-end is the name of a role')

    def test_shipped_roles_pass_name_check(self):
        asg = self.assignment()
        shipped = {'guide': 'Hướng dẫn chung.', 'roles': [dict(r) for r in asg.SHIPPED_ROLES]}
        self.assertGreaterEqual(len(shipped['roles']), 3)
        self.assertTrue(all(asg.name_looks_like_role(r['name']) for r in shipped['roles']))
        contracts.validate(self.block_raw(shipped))
        self.assertEqual([c for c, _ in self.lint_check(self.block_raw(shipped))[1] if c.startswith('assignment_')], [])

    # ---- A: turns and reports (THIET-KE-PHANCONG-A section 3, D19) --------------------------------------------------------------------
    def test_background_task_not_ended_at_first_result(self):
        self.sandbox()
        self.approve_row('P1')
        steps = flat(init(), agent(1, 'b1', 'tester', 'test nền', background=True), started('b1', 'tester', 'test nền'),
                     tool_result(2, 'b1', 'Async agent launched successfully.'), said(3, 'Đang chờ trợ lý nền.'), result('chưa xong', 0.01),
                     {'sleep': 0.5}, notified(4, 'b1', 'TEST NỀN ĐẠT'), said(5, 'Trợ lý nền đã báo.'), result('Lời cuối thật', 0.05))
        done, _ = self.drive(steps, 'P1')
        self.assertEqual((done['state'], done['turn_ended']), ('done', True))
        self.assertEqual((done['last_text'], done['cost_usd']), ('Lời cuối thật', 0.05), 'the last text and the cost come from the last result')
        self.approve_row('P2')
        done, _ = self.drive(steps[:6], 'P2')                                            # the stream ends before the task's notification
        self.assertEqual((done['state'], done['turn_ended']), ('incomplete', False), 'a result before the task closed does not end the turn')

    def test_background_report_from_task_notification(self):
        self.sandbox()
        self.approve_row()
        summary = 'BÁO CÁO NỀN 4711: mọi test đạt'
        only_task = notified(5, 'b2', 'XONG 2')
        del only_task['emit']['tool_use_id']                                             # a notification may name the task only
        finished, _ = self.drive(flat(init(), agent(1, 'b1', 'tester', 'test nền', background=True), started('b1', 'tester', 'test nền'),
                                      tool_result(2, 'b1', 'Async agent launched successfully. agentId: task-b1'), result('chờ', 0.01),
                                      notified(3, 'b1', summary, tokens=999), notified(4, 'b1', summary, tokens=999),
                                      agent(5, 'b2', 'front-end', 'trang nền', background=True), started('b2', 'front-end', 'trang nền'),
                                      tool_result(5, 'b2', 'Async agent launched successfully.'), only_task, result('xong', 0.02)))
        done = self.of('assignment.call_done')
        self.assertEqual(len(done), 2, 'exactly one per call')
        self.assertEqual((done[0]['call'], done[0]['role'], done[0]['status'], done[0]['report_length'], done[0]['usage']['total_tokens']),
                         ('b1', 'tester', 'completed', len(summary), 999))
        self.assertEqual((done[1]['call'], done[1]['role'], done[1]['status']), ('b2', 'front-end', 'completed'), 'found through its task_id')
        self.assertEqual((finished['state'], finished['turn_ended']), ('done', True))
        self.assertNotIn('4711', json.dumps([p for k, p in self.rows() if k != 'hook.exchange'], ensure_ascii=False), 'the report text is recorded only through the exchange gate (L0 reverses D19)')

    def test_foreground_report_taken_once(self):
        self.sandbox()
        self.approve_row()
        lines = FIXTURE.read_text(encoding='utf-8').splitlines()
        self.assertEqual(hashlib.sha256('\n'.join(lines).encode('utf-8') + b'\n').hexdigest(), 'a703831180f45c78744ec1b6ee3abcd0a49125387ae470dd2b81ed50ea1d5b96')
        done, _ = self.drive([{'emit': json.loads(line)} for line in lines])
        calls = self.of('assignment.call_done')
        self.assertEqual(sorted((c['call'], c['role'], c['report_length']) for c in calls),
                         [('toolu_fake0001', 'tester', len('PONG, 42')), ('toolu_fake0002', 'trợ lý chung', len('READY'))])
        self.assertNotIn('[Subagent hand-back]', json.dumps([p for _, p in self.rows()], ensure_ascii=False), 'the wrapper is never recorded')
        recorded = json.dumps([p for k, p in self.rows() if k.startswith('assignment.')], ensure_ascii=False)
        self.assertNotIn('PONG, 42', recorded, "a helper's report text is never recorded, only its length (D19)")
        self.assertEqual((done['state'], done['turn_ended'], done['cost_usd']), ('done', True, 0.09558539999999999))
        self.assertEqual(done['resolved_models'], {'toolu_fake0001': 'claude-haiku-5-5', 'toolu_fake0002': 'claude-sonnet-5-5'})

    # ---- A: the vai rule (D17) -----------------------------------------------------------------------------------------------------------
    def test_lead_rules_say_where_roles_go(self):
        self.sandbox()
        self.approve_row()
        _, backend = self.drive(flat(init(), result('xong', 0.01)))
        workdir, readonly = backend.opened[0]
        rules = Path(readonly['rules'])
        self.assertFalse(rules.resolve().is_relative_to(workdir.resolve()), 'the rules are outside the work folder')
        text = ' '.join(rules.read_text(encoding='utf-8').split())
        for said_text in ('write every NEW role and every EDITED role in the file doi-vai.md', 'never under .claude/',
                          'Claude Code refuses writes under .claude/agents', 'A role file is not reloaded in the middle of a session',
                          'through the general-purpose helper, with a description that opens "vai <name>:"', "the role's text at the start of the prompt"):
            self.assertIn(said_text, text)
        argv = backend.launched[0]['argv']
        self.assertEqual(Path(argv[argv.index('--append-system-prompt-file') + 1]), rules)
        self.assertEqual(argv[argv.index('--output-format') + 1], 'stream-json')

    def test_general_purpose_helper_named_by_vai_prefix(self):
        self.sandbox()
        self.approve_row()
        self.drive(flat(init(), call(1, 'g1', 'general-purpose', 'vai back-end-2: sửa API', model='claude-sonnet-5-5'),
                        call(5, 'g2', 'general-purpose', 'Tìm chỗ lỗi trong a.txt'), call(9, 'g3', 'general-purpose', 'vai Back_End: viết hoa'),
                        call(13, 'g4', 'front-end', 'vai khac: sửa trang'), result('xong', 0.01)))
        self.assertEqual([(c['call'], c['role']) for c in self.of('assignment.call')],
                         [('g1', 'back-end-2'), ('g2', 'trợ lý chung'), ('g3', 'trợ lý chung'), ('g4', 'front-end')])
        self.assertEqual([(c['call'], c['role']) for c in self.of('assignment.call_done')],
                         [('g1', 'back-end-2'), ('g2', 'trợ lý chung'), ('g3', 'trợ lý chung'), ('g4', 'front-end')])
        self.assertEqual(self.of('assignment.call')[1]['description'], 'Tìm chỗ lỗi trong a.txt')
        text = report.render_assignment(self.ledger.state_root, 'P1').splitlines()
        self.assertIn('  - back-end-2: 1 lần; model: claude-sonnet-5-5', text)
        self.assertIn('  - trợ lý chung: 2 lần; model: claude-sonnet-5-5', text)
        self.assertIn('    mô tả: vai Back_End: viết hoa', text)
        block = tracking.detail(self.ledger.state_root, 'P1', comparison=False)['assignment']['html']
        self.assertIn('<b>back-end-2</b>: 1 lần', block)
        self.assertIn('<b>trợ lý chung</b>: 2 lần', block)

    # ---- C: controls, green on the base too --------------------------------------------------------------------------------------------
    def test_plan_without_assignment_is_byte_identical(self):
        raw = sourced(plan_json(), decisions=[DECISION])
        validated = contracts.validate(raw)
        self.assertNotIn('assignment', validated)
        self.assertEqual(content_hash(validated), PLAIN_SHA_BASE)
        shown = self.propose(raw)
        self.assertFalse((self.ledger.state_root / 'assignment').exists(), 'no view folder')
        self.assertFalse({'assignment_view', 'assignment_template'} & set(shown))
        card = report.render_present(self.ledger.state_root, 'P1')
        self.assertNotIn('Phân công', card)
        self.assertNotIn('Thư mục xem', card)
        self.assertNotIn('assignment', tracking.detail(self.ledger.state_root, 'P1', comparison=False))

    def test_parts_run_unchanged(self):
        bonoi.BoNoi.test_parts_command_runs_and_shows(self)

    def test_opening_pages_adds_no_ledger_rows(self):
        from tests import dev31_page_js as page
        self.propose(sourced(plan_json(), decisions=[DECISION]))
        if importlib.util.find_spec('onecrew.v2.sandbox_run') and importlib.util.find_spec('onecrew.v2.assignment'):
            self.approve_row('P2')                                                       # the candidate: a plan with a run, too
            self.drive(flat(init(), call(1, 'c1', 'tester', 'test'), result('xong', 0.01)), 'P2')
        before = self.count_rows()
        names = ['P1'] + (['P2'] if before and importlib.util.find_spec('onecrew.v2.sandbox_run') else [])
        for name in names:
            tracking.detail(self.ledger.state_root, name, comparison=False)
            report.render_present(self.ledger.state_root, name)
        tracking.overview(self.ledger.state_root)
        with page.Served(self.ledger.state_root) as server:
            for name in names:
                where = urllib.parse.urlencode({'plan': 'plan-ns:' + name, 'project_id': self.ledger.project_id})
                for path in ('/', '/api/overview', '/api/task?' + where, '/api/task?' + where + '&lang=en'):
                    self.assertEqual(server.get(path)[0], 200, path)
        self.assertEqual(self.count_rows(), before, 'pages and APIs write nothing')

    def test_hook_refuses_write_to_view_folder(self):
        self.approved(None)
        document = active_plan.build(self.ledger, 'P1')
        target = self.ledger.state_root / 'assignment' / self.ledger.project_id / 'P1' / 'r1' / 'CLAUDE.md'
        verdict = hook_cli.judge_path(document, self.root, target, 'Writing is refused.')
        self.assertIsNotNone(verdict)
        self.assertEqual(verdict[0], 'protected')


if __name__ == '__main__':
    unittest.main()
