"""Test hop dong LEADDIEUPHOI ban 4: lead chi dieu phoi + khuon soat.

Di duong nguoi dung: hook stdin that (lead va vai phu co agent_id) va hai lenh `review template` / `review check`
tren du an git tam + so tam; ca thuan goi ham trong mo-dun moi. Tren goc (chua co mo-dun) moi ca do bang assert.
Giao dien ghim theo docstring kiem-leaddieuphoi.py.
"""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib import import_module
from pathlib import Path

TREE = Path(__file__).resolve().parent.parent
MARK = '[lead-dieu-phoi]'
START_ENV = dict(os.environ)
SHAPE_KEYS = {'v', 'turn', 'commit', 'ok', 'criteria', 'findings'}


def hx(b): return hashlib.sha256(b).hexdigest()


def need(case, name):
    try: return import_module(name)
    except ModuleNotFoundError as e: case.fail(f'mo-dun {name} chua co ({e})')


def git_exe():
    for c in (shutil.which('git'), r'C:\Program Files\Git\cmd\git.exe'):
        if c and Path(c).exists(): return c
    return 'git'


def tmp_env(home):
    for sub in ('home', 'local', 'roaming', 'tmp'): (home / sub).mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in START_ENV.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HOME=str(home / 'home'), USERPROFILE=str(home / 'home'), LOCALAPPDATA=str(home / 'local'),
               APPDATA=str(home / 'roaming'), TEMP=str(home / 'tmp'), TMP=str(home / 'tmp'), GIT_CONFIG_NOSYSTEM='1')
    return env


# ---------------- phong thu: du an git tam + so tam + plan co vai, chay bang lenh that ----------------
DRV = r'''import json, os, subprocess, sys, datetime as dt
from pathlib import Path
from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, namespaces, active_plan as ap
base = Path(sys.argv[1]); mode = sys.argv[2]; roles = sys.argv[3] == 'roles'; edit = sys.argv[4] == 'edit'; rules = sys.argv[5] == 'rules'; review = sys.argv[6] == 'review'
root = base / 'project'; state = base / 'state'; root.mkdir(parents=True)
def git(*a): subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@l')
(root / 'a.txt').write_text('one\n'); (root / 'b.py').write_text('x = 1\ny = 2\n'); git('add', '.'); git('commit', '-q', '-m', 'base')
c = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
     'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']}, 'assumptions': [], 'confidence': 'high', 'unknowns': []},
     'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'there'}], 'output': ['The sample exists'],
     'scope': {'owned': ['a.txt', 'b.py']}, 'non_goals': ['Nothing else'], 'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
     'milestones': [{'id': 'M1', 'title': 'M1', 'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print(1)']}}, 'covers': ['O1']}],
     'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None,
     'presentation': {'request': 'Sua mot dong chu.', 'user_sees': ['Co dong chu moi.'], 'acceptance_steps': ['Ban xem bang gop luc phat hanh.'], 'not_doing': 'Khong doi mau.', 'guard': 'May kiem tep.', 'risk': ['Khong co.']}}
if edit: c['authority'] = {'apply_to_project': False, 'auto_accept': [], 'branch_at': 'pinned_head', 'commands': False, 'edit': True, 'edit_tests': False, 'granted_actions': [], 'local_branches': [], 'self_decide': [], 'unconfined_commands': False}
if roles: c['assignment'] = {'guide': 'g', 'models': ['claude-sonnet-5-5'], 'max_usd': 1, 'max_tokens': 1000, 'roles': [{'name': 'viet', 'description': 'd', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'p'}]}
if review: c['milestones'].append({'id': 'MR', 'title': 'Soat doc lap.', 'max_repairs': 1, 'covers': [], 'verifier': {'type': 'reviewer', 'config': {'provider': 'codex', 'model': 'gpt-6-astra', 'max_minutes': 5, 'criteria': [{'id': 'R1', 'question': 'File: b.py. Judge only lines this diff adds or changes. Is x defined? Cite file:line. Fail if not.'}]}}})
if rules: (state / 'plans').mkdir(parents=True); (state / 'plans' / 'owner-rules.md').write_text('R1. x\n', encoding='utf-8')
ledger = Ledger(root, state)
plans.propose(ledger, 'P1', c, 'claude')
with ledger.transaction() as conn: st = plans.derive(ledger, conn, 'P1')
anchor = st['selector']; sha = st['revisions'][1]['sha']
doc = {'schema_version': 1, 'plan': 'P1', 'anchor': anchor, 'revision': 1, 'plan_sha': sha, 'status': 'approved', 'pending_revision': None, 'anchor_task': st['task_id'],
       'waiting': {'receipt_without_verdict': [], 'open_questions': [], 'run_in_progress': []}, 'mode': mode, 'title': 'Sample', 'output': c['output'], 'owned': c['scope']['owned'],
       'non_goals': c['non_goals'], 'frozen_tests': [], 'bash_deny': list(ap.DEFAULT_BASH_DENY), 'protected': list(ap.DEFAULT_PROTECTED) + [str(state / 'plans'), str(state)],
       'scratch': [], 'budget': c['budget'], 'attention': c['attention'], 'milestones': [{'id': 'M1', 'title': 'M1', 'state': 'pending', 'verifier': c['milestones'][0]['verifier'], 'runs': 0, 'repairs_left': 1, 'last_result': None}],
       'prompt_keywords': [], 'project': str(root.resolve()), 'state_root': str(Path(state).resolve()), 'exported_at': dt.datetime.now(dt.timezone.utc).isoformat(),
       'expires': (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=24)).isoformat()}
ap._write(namespaces.active_file(ledger, anchor), doc); ap._write(ap.project_file(root), doc)
print(json.dumps({'root': str(root), 'state': str(state)}))
'''


class Lab:
    def __init__(self, mode='enforce', roles=True, edit=True, rules=True, review=False, tools=None):
        self.base = Path(tempfile.mkdtemp(prefix='tlw-'))
        self.env = tmp_env(self.base / 'env')
        self.env['PYTHONPATH'] = str(TREE)
        drv = self.base / 'drv.py'; drv.write_text(DRV.replace("['Read', 'Edit']", repr(list(tools)) if tools else "['Read', 'Edit']"), encoding='utf-8')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(drv), str(self.base / 'x'), mode, 'roles' if roles else 'no', 'edit' if edit else 'ro',
                               'rules' if rules else 'no', 'review' if review else 'no'], env=self.env, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=300, cwd=str(TREE))
        if done.returncode != 0: raise RuntimeError('dung phong thu loi: ' + (done.stdout + done.stderr)[-500:])
        info = json.loads(done.stdout.strip().splitlines()[-1])
        self.root, self.state = Path(info['root']), Path(info['state'])
        self.n = 0

    def run(self, *tail, stdin=None, timeout=120):
        cmd = [sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(self.root), '--state-root', str(self.state), *tail]
        done = subprocess.run(cmd, input=stdin, capture_output=True, env=self.env, cwd=self.root, timeout=timeout)
        return done.returncode, done.stdout.decode('utf-8', 'replace'), done.stderr.decode('utf-8', 'replace')

    def hook(self, verb, tool=None, agent=False, id_=None, prompt=None, **ti):
        self.n += 1
        ev_ = {'session_id': 's1', 'cwd': str(self.root), 'hook_event_name': 'UserPromptSubmit' if verb == 'prompt' else 'PreToolUse', 'permission_mode': 'default'}
        if verb == 'prompt': ev_['prompt'] = prompt or 'lam tiep'
        else: ev_.update(tool_name=tool, tool_input=ti, tool_use_id=id_ or f'toolu_tlw_{self.n}')
        if agent: ev_.update(agent_id='agent-1', agent_type='viet')
        return self.run('hook', verb, stdin=json.dumps(ev_).encode('utf-8'))

    def edit(self, **kw): return self.hook('check', 'Edit', file_path=str(self.root / 'b.py'), old_string='x', new_string='z', **kw)
    def sh(self, command, **kw): return self.hook('check', 'Bash', command=command, **kw)

    def rules_lines(self):
        p = self.root / '.onecrew' / 'violations.jsonl'
        if not p.exists(): return []
        return [json.loads(x).get('rule', '') for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]

    def lw(self, kind): return [r for r in self.rules_lines() if 'lead_watch:' + kind in r]

    def switch(self, text):
        d = self.state / 'plans'; d.mkdir(parents=True, exist_ok=True); (d / 'lead-chi-dieu-phoi.json').write_text(text, encoding='utf-8')

    def close(self): shutil.rmtree(self.base, ignore_errors=True)


def marked(r): return MARK in r[1] or MARK in r[2]


def seq(calls):
    out = []
    for f in calls:
        r = f(); out.append((r[0], marked(r)))
    return out


class LabCase(unittest.TestCase):
    def lab(self, **kw):
        l = Lab(**kw); self.addCleanup(l.close); return l


# ---------------- ca thuan ----------------
def ev(tool, **ti): return {'tool_name': tool, 'tool_input': ti, 'cwd': 'C:/p'}
def evh(tool, **ti): return dict(ev(tool, **ti), agent_id='a1')


CL_CASES = [
    ('C1', ev('Edit', file_path='C:/p/onecrew/x.py'), 'edit'), ('C2', ev('Write', file_path='C:/p/Mau.cs'), 'edit'), ('C3', ev('NotebookEdit', notebook_path='C:/p/a.ipynb'), 'edit'),
    ('C3b', ev('MultiEdit', file_path='C:/p/x.py'), 'edit'),
    ('C4', evh('Edit', file_path='C:/p/x.py'), None), ('C5', ev('Edit', file_path='C:/p/README.md'), None), ('C6', ev('Write', file_path='C:/p/ghi-chu.txt'), None),
    ('C7', ev('Write', file_path='C:/p/.onecrew/scratch/soat-1.json'), None), ('C8', ev('Bash', command='git diff HEAD~1'), 'diff'),
    ('C9', ev('Bash', command='git -C C:/p diff'), 'diff'), ('C10', ev('Bash', command='git diff --stat'), None), ('C11', ev('Bash', command='git diff --name-only HEAD'), None),
    ('C12', ev('Bash', command='git show abc123'), 'diff'), ('C13', ev('Bash', command='git log -p -1'), 'diff'), ('C14', ev('Bash', command='git log --oneline'), None),
    ('C15', ev('Bash', command='git status'), None), ('C16', ev('PowerShell', command='git diff'), 'diff'),
    ('C17', ev('Bash', command='python -m unittest tests.a'), 'test'), ('C18', ev('Bash', command='cd x && pytest -q tests'), 'test'),
    ('C18b', ev('Bash', command='python -m pytest tests'), 'test'),
    ('C19', ev('Bash', command='onecrew verdict run P1 M1'), None), ('C20', ev('Bash', command='D:/r/onecrew.exe --project x verdict run P1 M1 -m pytest'), None),
    ('C21', evh('Bash', command='git diff'), None), ('C22', ev('Bash', command='echo hi'), None), ('C23', ev('Read', file_path='C:/p/x.py'), None),
    ('C24', ev('Bash', command='ls; git diff'), 'diff'), ('C25', {'tool_name': 'Edit', 'tool_input': 'chuoi'}, None), ('C26', ev('Bash', command=None), None),
    ('C27', ev('Bash', command='git diff --check'), None), ('C28', ev('Bash', command='git show --stat HEAD'), None),
    ('C29', ev('Bash', command='git diff -q'), None), ('C30', ev('Bash', command='git diff --shortstat'), None),
    ('C31', ev('Bash', command='git diff --numstat'), None), ('C32', ev('Bash', command='git diff --name-status'), None),
    ('C33', ev('Bash', command='ls\ngit diff'), 'diff'), ('C34', ev('Bash', command='cat x | git diff'), 'diff'),
]
DUE_CASES = [('D1', (1,), False), ('D2', (2,), False), ('D3', (3,), True), ('D4', (4,), False), ('D5', (7,), False), ('D6', (8,), True), ('D7', (13,), True),
             ('D8', (1, 0), True), ('D9', (2, 0), False), ('D10', (6, 5), True), ('D11', (7, 5), False)]
BLK_CASES = [('S1', '{"block": true}', True), ('S2', '\ufeff{"block": true}', True), ('S3', '{"block": "true"}', False), ('S4', '{"block": 1}', False),
             ('S5', '{"block": false}', False), ('S6', '[true]', False), ('S7', 'khong phai json', False), ('S8', '{}', False)]
HP_CASES = [('H1', evh('Bash', command='onecrew plan amend P1 --file x.json'), 'contract'), ('H2', evh('Bash', command='D:/r/onecrew.exe --project x plan propose P2 --file y'), 'contract'),
            ('H3', evh('PowerShell', command='onecrew plan respond P1 --file r.json'), 'contract'), ('H4', ev('Bash', command='onecrew plan amend P1 --file x.json'), None),
            ('H5', evh('Bash', command='onecrew plan show P1'), None), ('H6', evh('Bash', command='git diff'), None), ('H7', evh('Edit', file_path='x.py'), None),
            ('H8', evh('Bash', command='echo onecrew plan amend'), None)]
DEL_CASES = [('V1', {'roles': [{'name': 'a', 'tools': ['Read', 'Agent']}]}, ['a']), ('V2', {'roles': [{'name': 'a', 'tools': ['Read', 'Edit']}]}, []),
             ('V3', {'roles': [{'name': 'a'}]}, []), ('V4', {'roles': [{'name': 'b', 'tools': ['SendMessage']}, {'name': 'a', 'tools': ['Task']}]}, ['a', 'b']),
             ('V5', {'roles': [{'name': 'a', 'tools': ['mcp__ccd_session__start_session']}]}, ['a']),
             ('V6', {'roles': [{'name': 'a', 'tools': ['mcp__ccd_session_mgmt__send_message']}]}, ['a']), ('V7', {'roles': []}, []), ('V8', None, [])]
FILES = {'b.py': b'x = 1\ny = 2\n'}
CMT = 'c' * 40


def good(**kw):
    r = {'v': 1, 'turn': 'T1', 'commit': CMT, 'ok': True, 'criteria': [{'id': 'R1', 'pass': True}], 'findings': []}
    r.update(kw); return r


def fnd(line=2, level='block', **kw):
    f = {'file': 'b.py', 'line': line, 'level': level, 'file_sha': hx(FILES['b.py']), 'line_sha': hx(b'y = 2')}
    f.update(kw); return f


JD_CASES = [
    ('J1', good(), {}, 'ok'), ('J2', good(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[fnd()]), {}, 'findings'),
    ('J3', good(findings=[fnd()]), {}, 'contradiction'), ('J4', good(criteria=[{'id': 'R1', 'pass': False}]), {}, 'contradiction'),
    ('J5', good(ok=False), {}, 'contradiction'), ('J6', good(findings=[fnd(level='note')]), {}, 'ok'), ('J7', {'v': 1}, {}, 'shape'),
    ('J8', good(v=2), {}, 'shape'), ('J9', good(ok='true'), {}, 'shape'), ('J10', good(extra=1), {}, 'shape'), ('J11', good(findings=[fnd(line=0)]), {}, 'shape'),
    ('J12', good(findings=[fnd(level='high')]), {}, 'shape'), ('J13', 'khong dict', {}, 'shape'), ('J14', good(turn='T9'), {}, 'turn'), ('J15', good(commit='d' * 40), {}, 'commit'),
    ('J16', good(), {'tep': 'a' * 64, 'raw_sha': 'b' * 64}, 'tep'), ('J17', good(), {'tep': 'a' * 64, 'raw_sha': 'a' * 64}, 'ok'),
    ('J18', good(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[fnd(file_sha='0' * 64)]), {}, 'file_sha'),
    ('J19', good(ok=False, findings=[fnd(file='khong.py')]), {}, 'file_sha'), ('J20', good(ok=False, findings=[fnd(line=9)]), {}, 'line'),
    ('J21', good(ok=False, findings=[fnd(line_sha='0' * 64)]), {}, 'line'),
    ('J22', good(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[fnd(line=1, line_sha=hx(b'x = 1'))]), {}, 'findings'),
    ('J23', good(ok=False, findings=[fnd(level='note')]), {}, 'contradiction'),
    ('J24', good(findings=[fnd(level='note')], criteria=[{'id': 'R1', 'pass': True}]), {'tep': None, 'raw_sha': 'b' * 64}, 'ok'),
]


class TestClassify(unittest.TestCase):
    def test_cases(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        for cid, e, want in CL_CASES:
            with self.subTest(cid):
                self.assertEqual(lw.classify(copy.deepcopy(e), 'C:/p'), want, str(e)[:100])

    def test_pure_no_mutation(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        e = ev('Bash', command='git diff HEAD'); before = copy.deepcopy(e)
        lw.classify(e, 'C:/p'); self.assertEqual(e, before)


class TestDue(unittest.TestCase):
    def test_cases(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        for cid, a, want in DUE_CASES:
            with self.subTest(cid): self.assertIs(lw.due(*a), want)


class TestSwitch(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix='tlw-sw-')); self.addCleanup(shutil.rmtree, self.d, True)

    def put(self, text):
        (self.d / 'plans').mkdir(exist_ok=True); (self.d / 'plans' / 'lead-chi-dieu-phoi.json').write_text(text, encoding='utf-8')

    def test_blocking(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        self.assertIs(lw.blocking(self.d), False, 'khong co tep thi khong chan')
        for cid, t, want in BLK_CASES:
            with self.subTest(cid): self.put(t); self.assertIs(lw.blocking(self.d), want)

    def test_limit(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        self.assertEqual(lw.limit(self.d), 2)
        for text, want in (('{"limit": 5}', 5), ('{"limit": 0}', 0), ('{"limit": -1}', 2), ('{"limit": "5"}', 2), ('{"limit": 1.5}', 2), ('khong json', 2), ('{}', 2)):
            with self.subTest(text): self.put(text); self.assertEqual(lw.limit(self.d), want)


class TestHelperViolation(unittest.TestCase):
    def test_cases(self):
        lw = need(self, 'onecrew.v2.lead_watch')
        for cid, e, want in HP_CASES:
            with self.subTest(cid): self.assertEqual(lw.helper_violation(copy.deepcopy(e)), want, str(e)[:100])


class TestDelegatingRoles(unittest.TestCase):
    def test_cases(self):
        asg = need(self, 'onecrew.v2.assignment')
        self.assertTrue(hasattr(asg, 'delegating_roles'), 'assignment.delegating_roles chua co')
        for cid, b, want in DEL_CASES:
            with self.subTest(cid): self.assertEqual(asg.delegating_roles(copy.deepcopy(b)), want)


class TestJudge(unittest.TestCase):
    def test_cases(self):
        rf = need(self, 'onecrew.v2.review_frame')
        for cid, r, kw, want in JD_CASES:
            with self.subTest(cid): self.assertEqual(rf.judge(copy.deepcopy(r), CMT, FILES, 'T1', **kw), want)

    def test_order_shape_before_turn(self):
        rf = need(self, 'onecrew.v2.review_frame')
        self.assertEqual(rf.judge(good(turn='T9', v=2), CMT, FILES, 'T1'), 'shape')
        self.assertEqual(rf.judge(good(turn='T9', commit='d' * 40), CMT, FILES, 'T1'), 'turn')
        self.assertEqual(rf.judge(good(commit='d' * 40), CMT, FILES, 'T1', tep='a' * 64, raw_sha='b' * 64), 'commit')

    def test_crlf_line_sha_ignores_newline_chars(self):
        rf = need(self, 'onecrew.v2.review_frame')
        data = b'x = 1\r\ny = 2\r\n'
        f = fnd(file_sha=hx(data))
        self.assertEqual(rf.judge(good(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[f]), CMT, {'b.py': data}, 'T1'), 'findings')


# ---------------- duong nguoi dung: hook stdin that ----------------
class TestHookLead(LabCase):
    def test_lead_edit_reminds_at_third_once(self):
        l = self.lab(); got = seq([l.edit for _ in range(5)])
        self.assertEqual(got, [(0, False), (0, False), (0, True), (0, False), (0, False)])
        self.assertEqual(len(l.lw('edit')), 1)

    def test_helper_edit_never_counts(self):
        l = self.lab(); got = seq([lambda: l.edit(agent=True) for _ in range(5)])
        self.assertTrue(all(g == (0, False) for g in got), got)
        self.assertEqual(l.lw('edit'), [])

    def test_diff_counts_stat_status_verdict_do_not(self):
        l = self.lab()
        got = seq([lambda: l.sh('git diff') for _ in range(3)] + [lambda: l.sh('git diff --stat') for _ in range(4)]
                  + [lambda: l.sh('git status') for _ in range(4)] + [lambda: l.sh('onecrew verdict run P1 M1') for _ in range(4)])
        self.assertEqual([g[1] for g in got], [False, False, True] + [False] * 12)
        self.assertEqual(len(l.lw('diff')), 1)

    def test_tests_have_own_counter(self):
        l = self.lab(); got = seq([lambda: l.sh('python -m unittest tests.a') for _ in range(3)])
        self.assertEqual([g[1] for g in got], [False, False, True])
        self.assertEqual(len(l.lw('test')), 1); self.assertEqual(l.lw('diff'), [])

    def test_same_tool_use_id_counts_once(self):
        l = self.lab()
        got = seq([lambda: l.edit(id_='t1'), lambda: l.edit(id_='t1'), lambda: l.edit(id_='t2'), lambda: l.edit(id_='t3')])
        self.assertEqual([g[1] for g in got], [False, False, False, True])

    def test_reminder_repeats_every_five(self):
        l = self.lab(); got = [marked(l.edit()) for _ in range(9)]
        self.assertEqual(got, [False, False, True, False, False, False, False, True, False])

    def test_blocking_switch_enforce_blocks_third(self):
        l = self.lab(); l.switch('{"block": true}'); got = seq([l.edit for _ in range(4)])
        self.assertEqual(got, [(0, False), (0, False), (2, True), (0, False)])
        self.assertGreaterEqual(len(l.lw('edit')), 1)

    def test_blocking_switch_log_mode_only_reminds(self):
        l = self.lab(mode='log'); l.switch('{"block": true}'); got = seq([l.edit for _ in range(3)])
        self.assertEqual(got, [(0, False), (0, False), (0, True)])

    def test_limit_switch_moves_threshold(self):
        l = self.lab(); l.switch('{"limit": 4}'); got = [marked(l.edit()) for _ in range(6)]
        self.assertEqual(got, [False, False, False, False, True, False])

    def test_not_applied_without_roles_edit_or_rules(self):
        for kw in ({'roles': False}, {'edit': False}, {'rules': False}):
            with self.subTest(kw):
                l = self.lab(**kw); got = seq([l.edit for _ in range(4)])
                self.assertTrue(all(g == (0, False) for g in got), got); self.assertEqual(l.lw('edit'), [])

    def test_doc_and_scratch_edits_not_counted(self):
        l = self.lab()
        got = seq([lambda: l.hook('check', 'Edit', file_path=str(l.root / 'README.md'), old_string='a', new_string='b') for _ in range(4)]
                  + [lambda: l.hook('check', 'Write', file_path=str(l.root / '.onecrew' / 'scratch' / 'soat-1.json'), content='{}') for _ in range(4)])
        self.assertTrue(all(not g[1] for g in got), got); self.assertEqual(l.lw('edit'), [])

    def test_prompt_adds_rule_sentence_only_with_roles(self):
        l = self.lab(); rc, out, err = l.hook('prompt')
        l2 = self.lab(roles=False); rc2, out2, err2 = l2.hook('prompt')
        self.assertEqual(rc, 0); self.assertIn(MARK, out)
        self.assertEqual(rc2, 0); self.assertNotIn(MARK, out2)

    def test_broken_payloads_add_nothing(self):
        l = self.lab()
        r = l.run('hook', 'check', stdin=json.dumps({'tool_name': 'Edit', 'tool_input': 'chuoi', 'session_id': 's1', 'cwd': str(l.root)}).encode())
        r2 = l.run('hook', 'check', stdin=b'{khong json')
        self.assertIn(r[0], (0, 2)); self.assertNotIn(MARK, r[1] + r[2]); self.assertIn(r2[0], (0, 2)); self.assertNotIn(MARK, r2[1] + r2[2])


class TestHookOneBlock(LabCase):
    """Khi hook in cau nhac lead dong thoi voi mot loi bao khac (ENGINE_NOTICE cung di qua owner_context), stdout chi duoc co MOT khoi JSON."""

    def one_json(self, r):
        text = r[1].strip()
        try: return json.loads(text)
        except ValueError as e: self.fail(f'stdout khong phai dung mot json: {e}: {text[:300]!r}')

    def test_lead_reminder_with_engine_notice_is_one_json(self):
        l = self.lab(); cmd = 'codex exec "hoi" ; git diff'
        for _ in range(2):
            r = l.sh(cmd); self.assertEqual(r[0], 0, r[2]); self.assertNotIn(MARK, r[1] + r[2])
        r = l.sh(cmd); self.assertEqual(r[0], 0, r[2])
        doc = self.one_json(r)
        text = doc['hookSpecificOutput']['additionalContext']
        self.assertIn(MARK, text, 'cau nhac lead'); self.assertIn('engine-role', text, 'loi bao engine')
        self.assertEqual(len(l.lw('diff')), 1)

    def test_lead_reminder_alone_is_one_json(self):
        l = self.lab()
        for _ in range(2): l.sh('git diff')
        r = l.sh('git diff'); doc = self.one_json(r)
        self.assertIn(MARK, doc['hookSpecificOutput']['additionalContext'])


class TestHookHelper(LabCase):
    def test_helper_changing_contract_reminded_lead_and_show_not(self):
        l = self.lab()
        a = seq([lambda: l.sh('onecrew plan amend P1 --file x.json', agent=True)])[0]
        b = seq([lambda: l.sh('onecrew plan show P1', agent=True)])[0]
        c = seq([lambda: l.sh('onecrew plan amend P1 --file x.json')])[0]
        self.assertEqual([a, b, c], [(0, True), (0, False), (0, False)])
        self.assertEqual(len(l.lw('contract')), 1)

    def test_helper_changing_contract_blocked_with_switch(self):
        l = self.lab(); l.switch('{"block": true}')
        self.assertEqual(seq([lambda: l.sh('onecrew plan amend P1 --file x.json', agent=True)]), [(2, True)])

    def test_helper_respond_and_propose_reminded(self):
        for cmd in ('onecrew plan respond P1 --file r.json', 'onecrew plan propose P2 --file y.json'):
            with self.subTest(cmd):
                l = self.lab(); self.assertEqual(seq([lambda: l.sh(cmd, agent=True)]), [(0, True)])


# ---------------- hai lenh review ----------------
class TestReviewCommands(LabCase):
    def setUp(self):
        self.l = self.lab(review=True)
        self.head = subprocess.run([git_exe(), '-C', str(self.l.root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        self.data = (self.l.root / 'b.py').read_bytes()

    def F(self, **kw):
        r = good(commit=self.head); r.update(kw); return r

    def fd(self, line=2, **kw):
        lines = self.data.decode().splitlines()
        f = {'file': 'b.py', 'line': line, 'level': 'block', 'file_sha': hx(self.data), 'line_sha': hx(lines[line - 1].encode()) if line <= len(lines) else '0' * 64}
        f.update(kw); return f

    def put(self, name, r):
        f = self.l.base / f'{name}.json'; f.write_text(json.dumps(r), encoding='utf-8'); return f

    def check(self, f, *extra, turn='T1'):
        rc, out, err = self.l.run('review', 'check', '--file', str(f), '--repo', str(self.l.root), '--commit', 'HEAD', '--turn', turn, *extra)
        return rc, [x for x in out.splitlines() if x.strip()]

    def test_template_from_contract(self):
        rc, out, err = self.l.run('review', 'template', 'P1', '--milestone', 'MR', '--turn', 'T1')
        self.assertEqual(rc, 0, err)
        t = json.loads(out)
        self.assertEqual((t.get('v'), t.get('turn'), t.get('milestone')), (1, 'T1', 'MR'))
        self.assertEqual([c.get('id') for c in t.get('criteria', [])], ['R1'])
        self.assertTrue(t['criteria'][0].get('question'))
        self.assertEqual(sorted(t.get('scope', [])), ['a.txt', 'b.py'])
        self.assertEqual(t.get('result_path'), '.onecrew/scratch/soat-T1.json')
        self.assertEqual(set(t.get('fields', [])), SHAPE_KEYS)

    def test_template_unknown_milestone_exit_2(self):
        rc, out, err = self.l.run('review', 'template', 'P1', '--milestone', 'M9', '--turn', 'T1')
        self.assertEqual(rc, 2)

    def test_check_verdict_lines(self):
        fail = lambda **kw: self.F(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[self.fd()], **kw)
        cases = [('a', self.F(), (), (0, 'DAT ok')), ('b', fail(), (), (1, 'KHONG findings')), ('c', self.F(findings=[self.fd()]), (), (1, 'KHONG contradiction')),
                 ('d', self.F(turn='T9'), (), (1, 'KHONG turn')), ('e', good(commit='d' * 40), (), (1, 'KHONG commit')), ('f', {'v': 1}, (), (1, 'KHONG shape')),
                 ('g', self.F(ok=False, findings=[self.fd(line=9)]), (), (1, 'KHONG line')),
                 ('h', self.F(ok=False, findings=[self.fd(line_sha='0' * 64)]), (), (1, 'KHONG line')),
                 ('i', self.F(ok=False, findings=[self.fd(file_sha='0' * 64)]), (), (1, 'KHONG file_sha')),
                 ('j', self.F(), ('--tep', 'a' * 64), (1, 'KHONG tep'))]
        for cid, r, extra, (wrc, wline) in cases:
            with self.subTest(cid):
                rc, lines = self.check(self.put(cid, r), *extra)
                self.assertEqual(rc, wrc, lines); self.assertEqual(len(lines), 1, lines); self.assertTrue(lines[0].startswith(wline), lines)

    def test_check_tep_matches_raw_file(self):
        f = self.put('k', self.F())
        rc, lines = self.check(f, '--tep', hx(f.read_bytes()))
        self.assertEqual(rc, 0, lines); self.assertTrue(lines and lines[0].startswith('DAT ok'), lines)

    def test_check_writes_nothing(self):
        f = self.put('w', self.F())
        snap = lambda: sorted(p.relative_to(self.l.base).as_posix() for p in self.l.base.rglob('*') if p.is_file() and '.git' not in p.parts)
        before = snap(); self.check(f); self.assertEqual(snap(), before)

    def test_two_files_conflict_and_agree(self):
        a = self.put('a', self.F())
        b = self.put('b', self.F(ok=False, criteria=[{'id': 'R1', 'pass': False}], findings=[self.fd()]))
        rc, out, err = self.l.run('review', 'check', '--file', str(a), '--file', str(b), '--repo', str(self.l.root), '--commit', 'HEAD', '--turn', 'T1')
        lines = [x for x in out.splitlines() if x.strip()]
        self.assertEqual(rc, 1); self.assertEqual(len(lines), 1, lines)
        self.assertTrue(lines[0].startswith('KHONG conflict'), lines); self.assertIn('review template', lines[0])
        rc, out, err = self.l.run('review', 'check', '--file', str(a), '--file', str(a), '--repo', str(self.l.root), '--commit', 'HEAD', '--turn', 'T1')
        self.assertEqual(rc, 0); self.assertTrue(out.strip().startswith('DAT ok'), out)

    def test_two_files_one_tep_no_false_conflict(self):
        a = self.put('a', self.F())
        b = self.l.base / 'b2.json'; b.write_text(json.dumps(self.F(), indent=2) + '\n', encoding='utf-8')
        self.assertNotEqual(a.read_bytes(), b.read_bytes())
        rc, out, err = self.l.run('review', 'check', '--file', str(a), '--file', str(b), '--repo', str(self.l.root), '--commit', 'HEAD', '--turn', 'T1',
                                  '--tep', hx(a.read_bytes()))
        lines = [x for x in out.splitlines() if x.strip()]
        self.assertEqual(rc, 0, (out, err)); self.assertEqual(len(lines), 1, lines); self.assertTrue(lines[0].startswith('DAT ok'), lines)

    def test_template_without_project_and_state_root(self):
        cmd = [sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', 'review', 'template', 'P1', '--milestone', 'MR', '--turn', 'T1']
        done = subprocess.run(cmd, capture_output=True, env=self.l.env, cwd=self.l.root, timeout=120)
        out, err = done.stdout.decode('utf-8', 'replace'), done.stderr.decode('utf-8', 'replace')
        self.assertEqual(done.returncode, 0, err)
        t = json.loads(out)
        self.assertEqual((t.get('turn'), t.get('milestone')), ('T1', 'MR')); self.assertEqual([c.get('id') for c in t.get('criteria', [])], ['R1'])

    def test_missing_file_exit_2(self):
        rc, lines = self.check(self.l.base / 'khong-co.json'); self.assertEqual(rc, 2)


# ---------------- lint canh bao vai giao viec ----------------
class TestLintRoleDelegates(LabCase):
    def contract(self, tools):
        c = {'schema_version': 2, 'title': 'Mau', 'size': 'S', 'origin': {'by': 'owner', 'at': '2026-12-21', 'quote': 'mau'},
             'understanding': {'restated_goal': 'Sua mot dong.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']}, 'assumptions': [{'evidence': 'a.txt:1', 'text': 'Co tep.'}],
                               'confidence': 'high', 'unknowns': [], 'no_unknowns_because': 'Viec nho.'},
             'preconditions': [{'id': 'P1', 'check': 'ref_resolves', 'args': {'repo': '.', 'ref': 'HEAD'}, 'why': 'Co commit.'}], 'output': ['Dong moi.'], 'scope': {'owned': ['a.txt']},
             'non_goals': ['Khong doi mau.'], 'items': [{'id': 'I1', 'milestone': 'M1', 'source': 'D1', 'tier': 'must', 'title': 'Dong moi.'}],
             'decisions': [{'id': 'D1', 'choice': 'Sua tai cho.', 'alternative': 'Viet lai.', 'cost': 'Khong.'}],
             'milestones': [{'id': 'M1', 'title': 'Kiem.', 'mode': 'once', 'max_repairs': 1, 'covers': ['O1'],
                             'verifier': {'type': 'command', 'config': {'argv': ['git', 'status'], 'cwd': None, 'max_minutes': 1}}}],
             'options': None, 'budget': {'max_calls': 20, 'time': 60}, 'attention': {'questions': 1}, 'stop': {'max_repairs_total': 2, 'max_stuck': 2},
             'presentation': {'request': 'Sua dong chu.', 'user_sees': ['Co dong chu moi.'], 'acceptance_steps': ['Ban xem bang gop luc phat hanh.'], 'not_doing': 'Khong doi mau.',
                              'guard': 'May kiem tep.', 'risk': ['Khong co.']},
             'authority': {'apply_to_project': False, 'auto_accept': [], 'branch_at': 'pinned_head', 'commands': False, 'edit': True, 'edit_tests': False, 'granted_actions': [],
                           'local_branches': [], 'self_decide': [], 'unconfined_commands': False},
             'owner_gate': {'acceptance': 'internal', 'amendments': 'record-minor'}, 'profile_version': None,
             'assignment': {'guide': 'g', 'models': ['claude-sonnet-5-5'], 'max_usd': 1, 'max_tokens': 1000,
                            'roles': [{'name': 'viet', 'description': 'd', 'tools': list(tools), 'model': 'claude-sonnet-5-5', 'prompt': 'p'}]}}
        c['milestones'].append({'id': 'MR', 'title': 'Soat.', 'max_repairs': 1, 'covers': [], 'verifier': {'type': 'reviewer', 'config': {
            'provider': 'codex', 'model': 'gpt-6-astra', 'max_minutes': 5, 'criteria': [
                {'id': 'R1', 'question': 'File: a.txt. Judge only lines this diff adds or changes. Is the line plain text? Cite file:line. Fail if not.'}]}}})
        return c

    def lint(self, tools):
        l = self.lab()
        f = l.base / 'mau.json'; f.write_text(json.dumps(self.contract(tools), ensure_ascii=False), encoding='utf-8')
        rc, out, err = l.run('plan', 'lint', '--file', str(f), '--author', 'claude-opus-5-5'); return rc, out + err

    def test_warns_when_role_declares_agent(self):
        rc, text = self.lint(['Read', 'Agent']); self.assertEqual(rc, 0, text); self.assertIn('[role_delegates]', text)

    def test_silent_when_role_has_no_delegating_tool(self):
        rc, text = self.lint(['Read', 'Edit']); self.assertEqual(rc, 0, text); self.assertNotIn('[role_delegates]', text)


# ---------------- dien tap: cac buoc nghiem thu cua chu, bang lenh that ----------------
class TestDienTap(LabCase):
    """Dien tap theo buoc chu lam: (1) lead sua ma, nhac lan ba; vai phu thi khong; (2) bat cong tac chan, lead lan ba bi chan,
    vai phu doi hop dong bi nhac; (3) khuon soat: template roi check tep ket qua dung/sai, kiem tep."""

    def test_walkthrough(self):
        l = self.lab(review=True)
        # buoc 1
        self.assertEqual([marked(l.edit(agent=True)) for _ in range(4)], [False] * 4, 'vai phu sua khong nhac')
        self.assertEqual([marked(l.edit()) for _ in range(3)], [False, False, True], 'lead sua lan ba bi nhac')
        self.assertTrue(any('lead_watch:edit' in r for r in l.rules_lines()), l.rules_lines())
        # buoc 2
        l.switch('{"block": true}')
        got = [l.edit() for _ in range(5)]
        self.assertTrue(any(r[0] == 2 and MARK in r[1] + r[2] for r in got), [(r[0], marked(r)) for r in got])
        r = l.sh('onecrew plan amend P1 --file x.json', agent=True)
        self.assertEqual((r[0], marked(r)), (2, True), 'vai phu doi hop dong bi chan khi bat cong tac')
        # buoc 3
        rc, out, err = l.run('review', 'template', 'P1', '--milestone', 'MR', '--turn', 'T7')
        self.assertEqual(rc, 0, err); t = json.loads(out)
        self.assertEqual(t['turn'], 'T7'); self.assertEqual(t['result_path'], '.onecrew/scratch/soat-T7.json')
        head = subprocess.run([git_exe(), '-C', str(l.root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        res = {'v': 1, 'turn': 'T7', 'commit': head, 'ok': True, 'criteria': [{'id': c['id'], 'pass': True} for c in t['criteria']], 'findings': []}
        p = l.root / t['result_path']; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(res), encoding='utf-8')
        sha = hx(p.read_bytes())
        rc, out, err = l.run('review', 'check', '--file', str(p), '--repo', str(l.root), '--commit', 'HEAD', '--turn', 'T7', '--tep', sha)
        self.assertEqual((rc, out.strip().split()[:2]), (0, ['DAT', 'ok']), out + err)
        rc, out, err = l.run('review', 'check', '--file', str(p), '--repo', str(l.root), '--commit', 'HEAD', '--turn', 'T7', '--tep', '0' * 64)
        self.assertEqual(rc, 1); self.assertTrue(out.startswith('KHONG tep'), out)
        res['ok'] = False; p.write_text(json.dumps(res), encoding='utf-8')
        rc, out, err = l.run('review', 'check', '--file', str(p), '--repo', str(l.root), '--commit', 'HEAD', '--turn', 'T7')
        self.assertEqual(rc, 1); self.assertTrue(out.startswith('KHONG contradiction'), out)


if __name__ == '__main__':
    unittest.main()
