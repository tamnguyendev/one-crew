"""CHIPHI45: context watch for the lead (150k / 300k), machine-built lead handoff, cost per role and model, Read counting.

User-path tests. Hooks run as subprocesses with the documented stdin JSON on a temporary git project and a temporary ledger; `track handoff make|show`
and `track cost` run through the real CLI. Expected numbers are constants worked out by hand from the sample logs (never computed by product code).
The new modules are imported inside each test, so on a base without them every test is red BY ASSERTION, not by an ImportError at collection.

Prices per million tokens (default table 21/12/2026): Opus 5.5 in 4 / out 20 / cache read 0.20; Sonnet 5.5 2 / 10 / 0.10; Haiku 5.5 0.10 / 0.50 / 0.01;
cache write 5 minutes = 1.25 x input, 1 hour = 2 x input.
"""
import datetime as dt
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TREE = Path(__file__).resolve().parent.parent
MARK = '[ngu-canh]'
START_ENV = dict(os.environ)

# ---------------------------------------------------------------------------------------------------------------------------------------
# temporary project + ledger with an approved plan P1 (roles viet/sonnet, authority.edit, owner-rules present)
# ---------------------------------------------------------------------------------------------------------------------------------------
CONTRACT_SRC = r'''
import json, os, subprocess, sys, datetime as dt
from pathlib import Path
from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, namespaces, active_plan as ap
def contract(roles, edit, review=False):
    c = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
         'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']}, 'assumptions': [], 'confidence': 'high', 'unknowns': []},
         'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'there'}], 'output': ['The sample exists'],
         'scope': {'owned': ['a.txt', 'b.py']}, 'non_goals': ['Nothing else'], 'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
         'milestones': [{'id': 'M1', 'title': 'M1', 'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print(1)']}}, 'covers': ['O1']}],
         'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None,
         'presentation': {'request': 'Sua mot dong chu.', 'user_sees': ['Co dong chu moi.'], 'acceptance_steps': ['Ban xem bang gop luc phat hanh.'], 'not_doing': 'Khong doi mau.', 'guard': 'May kiem tep.', 'risk': ['Khong co.']}}
    if edit: c['authority'] = {'apply_to_project': False, 'auto_accept': [], 'branch_at': 'pinned_head', 'commands': False, 'edit': True, 'edit_tests': False, 'granted_actions': [], 'local_branches': [], 'self_decide': [], 'unconfined_commands': False}
    if roles: c['assignment'] = {'guide': 'g', 'models': ['claude-sonnet-5-5'], 'max_usd': 1, 'max_tokens': 1000, 'roles': [{'name': 'viet', 'description': 'd', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'p'}]}
    return c
'''

DRV = CONTRACT_SRC + r'''
base = Path(sys.argv[1]); mode = sys.argv[2]; roles = sys.argv[3] == 'roles'; edit = sys.argv[4] == 'edit'; rules = sys.argv[5] == 'rules'
root = base / 'project'; state = base / 'state'; root.mkdir(parents=True)
def git(*a): subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@l')
(root / 'a.txt').write_text('one\n'); (root / 'b.py').write_text('x = 1\ny = 2\n'); git('add', '.'); git('commit', '-q', '-m', 'base')
c = contract(roles, edit)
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

# amends plan P1 in the ledger (a new revision), the way an owner-side amendment would
AMEND = CONTRACT_SRC + r'''
root = Path(sys.argv[1]); state = Path(sys.argv[2])
c = contract(True, True); c['title'] = 'Sample, amended'
plans.amend(Ledger(root, state), 'P1', c, 'owner asked for a change', 'claude')
print('amended')
'''


def tmp_env(home):
    for sub in ('home', 'local', 'roaming', 'tmp'):
        (home / sub).mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in START_ENV.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HOME=str(home / 'home'), USERPROFILE=str(home / 'home'), LOCALAPPDATA=str(home / 'local'),
               APPDATA=str(home / 'roaming'), TEMP=str(home / 'tmp'), TMP=str(home / 'tmp'), GIT_CONFIG_NOSYSTEM='1', PYTHONPATH=str(TREE))
    return env


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_rows(path, rows, mode='w', tail=''):
    with open(path, mode, encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
        f.write(tail)


def asst(mid, tokens=None, model='claude-opus-5-5', blocks=(), side=False, usage=None):
    """An assistant turn. `tokens` = input + cache creation + cache read in total (10 fresh input, the rest cache read)."""
    u = usage or ({'input_tokens': 10, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': tokens - 10, 'output_tokens': 5} if tokens
                  else {'input_tokens': 1, 'output_tokens': 1})
    stamp = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=60)).isoformat(timespec='milliseconds').replace('+00:00', 'Z')      # always a minute old
    return {'type': 'assistant', 'isSidechain': side, 'sessionId': 's1', 'timestamp': stamp,
            'message': {'id': mid, 'role': 'assistant', 'model': model, 'content': list(blocks), 'usage': u}}


def tool_use(i, name):
    return {'type': 'tool_use', 'id': i, 'name': name, 'input': {}}


def result_row(i, text, side=False):
    return {'type': 'user', 'isSidechain': side, 'sessionId': 's1', 'message': {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': i, 'content': text}]}}


class Lab:
    """Temporary git project + temporary ledger + temporary environment. Everything runs as the real CLI (python -m onecrew) in subprocesses."""

    def __init__(self, mode='enforce', roles=True, edit=True, rules=True):
        self.base = Path(tempfile.mkdtemp(prefix='cp45-'))
        self.env = tmp_env(self.base / 'env')
        (self.base / 'drv.py').write_text(DRV, encoding='utf-8')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(self.base / 'drv.py'), str(self.base / 'x'), mode, 'roles' if roles else 'no',
                               'edit' if edit else 'ro', 'rules' if rules else 'no'], env=self.env, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=300)
        if done.returncode != 0:
            raise RuntimeError('lab setup failed: ' + (done.stdout + done.stderr)[-600:])
        info = json.loads(done.stdout.strip().splitlines()[-1])
        self.root, self.state = Path(info['root']), Path(info['state'])
        self.n = 0

    def close(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def run(self, *tail, stdin=None, timeout=180):
        cmd = [sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(self.root), '--state-root', str(self.state), *tail]
        done = subprocess.run(cmd, input=stdin, capture_output=True, env=self.env, cwd=self.root, timeout=timeout)
        return done.returncode, done.stdout.decode('utf-8', 'replace'), done.stderr.decode('utf-8', 'replace')

    def hook(self, verb, transcript=None, agent=False, prompt=None):
        self.n += 1
        e = {'session_id': 's1', 'cwd': str(self.root), 'hook_event_name': 'UserPromptSubmit' if verb == 'prompt' else 'PreToolUse', 'permission_mode': 'default'}
        if verb == 'prompt':
            e['prompt'] = prompt or 'Lam tiep nhe.'
        else:
            e.update(tool_name='Bash', tool_input={'command': 'echo hi'}, tool_use_id=f'toolu_cp45_{self.n}')
        if transcript is not None:
            e['transcript_path'] = str(transcript)
        if agent:
            e.update(agent_id='agent-1', agent_type='viet')
        return self.run('hook', verb, stdin=json.dumps(e).encode('utf-8'))

    def violations(self):
        p = self.root / '.onecrew' / 'violations.jsonl'
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]

    def rules_of(self, prefix):
        return [v.get('rule', '') for v in self.violations() if str(v.get('rule', '')).startswith(prefix)]

    def plans_file(self, name, text):
        d = self.state / 'plans'
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(text, encoding='utf-8')

    def head(self):
        return self.git('rev-parse', 'HEAD').stdout.strip()

    def git(self, *a):
        return subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=T', '-c', 'user.email=t@l', *a], capture_output=True, text=True, env=self.env)

    def snapshot(self):
        out = {}
        for base in (self.state, self.root):
            for p in base.rglob('*'):
                if p.is_file() and '.git' not in p.parts:
                    out[str(p)] = sha(p)
        return out

    def transcript(self, name, tokens_list, extra=()):
        p = self.base / name
        write_rows(p, [*extra, *[asst(f'a{i}', t) for i, t in enumerate(tokens_list)]])
        return p


def lines_of(out):
    return [x for x in out.splitlines() if x.strip()]


def marked(r):
    return MARK in r[1] or MARK in r[2]


def context_text(r):
    """additionalContext of a hook reply when stdout is the JSON reply, else the raw output."""
    try:
        o = json.loads(r[1])
        return o['hookSpecificOutput']['additionalContext']
    except Exception:
        return r[1] + r[2]


def never_denies(r):
    try:
        o = json.loads(r[1]) if r[1].strip() else {}
    except Exception:
        return True
    hso = o.get('hookSpecificOutput', {}) if isinstance(o, dict) else {}
    return r[0] == 0 and 'decision' not in o and 'permissionDecision' not in hso


# ---------------------------------------------------------------------------------------------------------------------------------------
# sample session with known numbers (lead opus + lead sonnet + three side roles)
# ---------------------------------------------------------------------------------------------------------------------------------------
def build_session(d, with_viet=False, viet_model='claude-opus-5-5'):
    """Main log + subagents. Lead opus message m1 appears twice (the later copy wins: 50 output). A sidechain row and a broken line are ignored."""
    root = Path(d) / 'cl'
    root.mkdir(exist_ok=True)
    main = root / 'sid1.jsonl'
    u1 = {'input_tokens': 100, 'output_tokens': 10, 'cache_read_input_tokens': 1000, 'cache_creation_input_tokens': 2000,
          'cache_creation': {'ephemeral_1h_input_tokens': 1500, 'ephemeral_5m_input_tokens': 500}}
    write_rows(main, [asst('m1', blocks=[tool_use('r1', 'Read')], usage=u1), result_row('r1', 'x' * 400), asst('m1', usage=dict(u1, output_tokens=50)),
                      asst('m2', model='claude-sonnet-5-5', usage={'input_tokens': 10, 'output_tokens': 5}),
                      asst('m3', side=True, usage={'input_tokens': 7777, 'output_tokens': 7777})], tail='{broken line\n')
    sub = root / 'sid1' / 'subagents'
    sub.mkdir(parents=True, exist_ok=True)

    def agent(aid, role, model, usage, meta=True):
        write_rows(sub / f'agent-{aid}.jsonl', [asst(f'x{aid}', model=model, side=True, usage=usage)])
        if meta:
            (sub / f'agent-{aid}.meta.json').write_text(json.dumps({'agentType': role, 'model': model}), encoding='utf-8')
    agent('a1', 'back-end', 'claude-sonnet-5-5', {'input_tokens': 1000, 'output_tokens': 200, 'cache_read_input_tokens': 5000, 'cache_creation_input_tokens': 1000})
    agent('a2', 'doc-loc', 'claude-haiku-5-5', {'input_tokens': 4000, 'output_tokens': 100, 'cache_read_input_tokens': 0, 'cache_creation_input_tokens': 0})
    agent('a3', None, 'claude-sonnet-5-5', {'input_tokens': 5, 'output_tokens': 5}, meta=False)
    if with_viet:
        agent('a4', 'viet', viet_model, {'input_tokens': 300, 'output_tokens': 30})
    return main


# Expected rows (role, model) -> usage; usd worked out by hand (USD):
#   back-end sonnet   1000*2 + 200*10 + 5000*0.1 + 1000*2.5          = 7000 / 1e6   = 0.007
#   chua-biet sonnet  5*2 + 5*10                                      = 60 / 1e6     = 0.00006
#   lead opus         100*4 + 50*20 + 1000*0.2 + 500*5 + 1500*8       = 16100 / 1e6  = 0.0161
#   lead sonnet       10*2 + 5*10                                     = 70 / 1e6     = 0.00007
#   doc-loc haiku     4000*0.1 + 100*0.5                              = 450 / 1e6    = 0.00045   (only when haiku has a price)
ROWS = {
    ('back-end', 'claude-sonnet-5-5'): (dict(zip(('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h'), (1000, 200, 5000, 1000, 0))), 1, 0.007),
    ('chua-biet', 'claude-sonnet-5-5'): (dict(zip(('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h'), (5, 5, 0, 0, 0))), 1, 0.00006),
    ('doc-loc', 'claude-haiku-5-5'): (dict(zip(('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h'), (4000, 100, 0, 0, 0))), 1, 0.00045),
    ('lead', 'claude-opus-5-5'): (dict(zip(('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h'), (100, 50, 1000, 500, 1500))), 1, 0.0161),
    ('lead', 'claude-sonnet-5-5'): (dict(zip(('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h'), (10, 5, 0, 0, 0))), 1, 0.00007),
}
PRICE_OPUS = {'in': 4, 'out': 20, 'cache_read': 0.2, 'cache_write_5m': 5, 'cache_write_1h': 8}
PRICE_SONNET = {'in': 2, 'out': 10, 'cache_read': 0.1, 'cache_write_5m': 2.5, 'cache_write_1h': 4}
PRICE_HAIKU = {'in': 0.1, 'out': 0.5, 'cache_read': 0.01, 'cache_write_5m': 0.125, 'cache_write_1h': 0.2}
TOTAL_NO_HAIKU = 0.007 + 0.00006 + 0.0161 + 0.00007      # 0.02323
TOTAL_ALL = TOTAL_NO_HAIKU + 0.00045                      # 0.02368


class Base(unittest.TestCase):
    def mod(self, name):
        try:
            return importlib.import_module('onecrew.v2.' + name)
        except ImportError as e:
            self.fail(f'onecrew.v2.{name} is missing: {e}')

    def lab(self, **kw):
        lab = Lab(**kw)
        self.addCleanup(lab.close)
        return lab

    def tmp(self):
        d = Path(tempfile.mkdtemp(prefix='cp45-t-'))
        self.addCleanup(shutil.rmtree, d, True)
        return d


# ---------------------------------------------------------------------------------------------------------------------------------------
# the user path: hooks by stdin, handoff and cost by the CLI
# ---------------------------------------------------------------------------------------------------------------------------------------
class TestDienTap(Base):
    # ---- hook: thresholds -------------------------------------------------------------------------------------------------------

    def test_120k_silent(self):
        lab = self.lab()
        r = lab.hook('check', lab.transcript('t.jsonl', [120000]))
        self.assertEqual(r[0], 0, r)
        self.assertFalse(marked(r), r)
        self.assertEqual(lab.rules_of('context_watch:'), [])

    def test_149999_silent_150000_reminds(self):
        lab = self.lab()
        self.assertFalse(marked(lab.hook('check', lab.transcript('t1.jsonl', [149999]))))
        lab2 = self.lab()
        r = lab2.hook('check', lab2.transcript('t2.jsonl', [150000]))
        self.assertTrue(marked(r), r)
        self.assertEqual(lab2.rules_of('context_watch:'), ['context_watch:low'])

    def test_160k_reminds_once_with_counts_then_again_after_50k(self):
        lab = self.lab()
        p = lab.transcript('t.jsonl', [160000], extra=[asst('r0', blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 4321)])
        a = lab.hook('check', p)
        b = lab.hook('check', p)
        self.assertTrue(marked(a), a)
        self.assertEqual(a[0], 0)
        text = context_text(a)
        self.assertIn('160', text)
        self.assertIn('Read 1', text)
        self.assertTrue(any(s in text for s in ('4321', '4,321', '4.321', '4.3', '4,3')), 'the Read character count is missing: ' + text)
        self.assertFalse(marked(b), 'the same size must not remind twice')
        write_rows(p, [asst('r1', 215000, blocks=[tool_use('t2', 'Read')]), result_row('t2', 'y' * 100)], 'a')
        c = lab.hook('check', p)
        self.assertTrue(marked(c), 'a 50k rise must remind again')
        self.assertIn('Read 2', context_text(c))
        self.assertNotIn('Read 3', context_text(c))
        self.assertEqual(lab.rules_of('context_watch:'), ['context_watch:low'] * 2)
        for v in lab.violations():
            if str(v.get('rule', '')).startswith('context_watch:'):
                self.assertEqual(v.get('event'), 'reminded')

    def test_reminds_at_most_three_times(self):
        lab = self.lab()
        lab.plans_file('chi-phi.json', '{"low": 100000, "high": 900000}')
        p = lab.transcript('t.jsonl', [100000])
        got = [marked(lab.hook('check', p))]
        for t in (150000, 200000, 250000, 300000):
            write_rows(p, [asst(f'u{t}', t)], 'a')
            got.append(marked(lab.hook('check', p)))
        self.assertEqual(got, [True, True, True, False, False])
        self.assertEqual(lab.rules_of('context_watch:'), ['context_watch:low'] * 3)

    def test_310k_reminds_handoff_only_high(self):
        lab = self.lab()
        r = lab.hook('check', lab.transcript('t.jsonl', [310000]))
        self.assertTrue(marked(r), r)
        self.assertIn('handoff make', context_text(r))
        self.assertIn('310', context_text(r))
        self.assertEqual(r[0], 0)
        self.assertEqual(lab.rules_of('context_watch:'), ['context_watch:high'])

    def test_low_then_high_two_lines(self):
        lab = self.lab()
        p = lab.transcript('t.jsonl', [160000])
        a = lab.hook('check', p)
        write_rows(p, [asst('h', 310000)], 'a')
        b = lab.hook('check', p)
        self.assertTrue(marked(a) and marked(b))
        self.assertNotIn('handoff make', context_text(a))
        self.assertIn('handoff make', context_text(b))
        self.assertEqual(lab.rules_of('context_watch:'), ['context_watch:low', 'context_watch:high'])

    def test_side_role_is_not_reminded(self):
        lab = self.lab()
        r = lab.hook('check', lab.transcript('t.jsonl', [400000]), agent=True)
        self.assertEqual(r[0], 0)
        self.assertFalse(marked(r))
        self.assertEqual(lab.rules_of('context_watch:'), [])

    def test_plan_without_roles_edit_or_rules_is_not_watched(self):
        for kw in ({'roles': False}, {'edit': False}, {'rules': False}):
            lab = self.lab(**kw)
            r = lab.hook('check', lab.transcript('t.jsonl', [400000]))
            self.assertEqual(r[0], 0, (kw, r))
            self.assertFalse(marked(r), kw)
            self.assertEqual(lab.rules_of('context_watch:'), [], kw)

    def test_never_blocks_even_in_enforce(self):
        lab = self.lab(mode='enforce')
        r = lab.hook('check', lab.transcript('t.jsonl', [900000]))
        self.assertTrue(marked(r), 'the reminder is the only effect')
        self.assertTrue(never_denies(r), r)
        r2 = lab.hook('prompt', lab.transcript('t2.jsonl', [900000]))
        self.assertTrue(never_denies(r2), r2)

    # ---- hook: configuration ----------------------------------------------------------------------------------------------------

    def test_owner_thresholds_100k_200k(self):
        lab = self.lab()
        lab.plans_file('chi-phi.json', '{"low": 100000, "high": 200000}')
        p = lab.transcript('t.jsonl', [120000])
        a = lab.hook('check', p)
        write_rows(p, [asst('h', 210000)], 'a')
        b = lab.hook('check', p)
        self.assertTrue(marked(a) and marked(b))
        self.assertEqual(lab.rules_of('context_watch:'), ['context_watch:low', 'context_watch:high'])

    def test_owner_thresholds_with_bom(self):
        lab = self.lab()
        lab.plans_file('chi-phi.json', '\ufeff{"low": 100000, "high": 200000}')
        self.assertTrue(marked(lab.hook('check', lab.transcript('t.jsonl', [120000]))))

    def test_off_true_is_silent(self):
        lab = self.lab()
        lab.plans_file('chi-phi.json', '{"off": true}')
        r = lab.hook('check', lab.transcript('t.jsonl', [400000]))
        self.assertEqual(r[0], 0)
        self.assertFalse(marked(r))
        self.assertEqual(lab.rules_of('context_watch:'), [])

    def test_off_with_wrong_type_does_not_switch_off(self):
        for text in ('{"off": 1}', '{"off": "true"}'):
            lab = self.lab()
            lab.plans_file('chi-phi.json', text)
            self.assertTrue(marked(lab.hook('check', lab.transcript('t.jsonl', [400000]))), text)

    def test_wrong_threshold_values_fall_back_to_150_300(self):
        for text in ('{"low": 100000, "high": 100000}', '{"low": 300000, "high": 150000}', '{"low": 0, "high": 200000}', '{"low": "1", "high": 200000}',
                     '{"low": true, "high": 200000}', 'not json', '[1]'):
            lab = self.lab()
            lab.plans_file('chi-phi.json', text)
            self.assertFalse(marked(lab.hook('check', lab.transcript('t.jsonl', [120000]))), 'must stay silent at 120k with defaults: ' + text)
            lab2 = self.lab()
            lab2.plans_file('chi-phi.json', text)
            self.assertTrue(marked(lab2.hook('check', lab2.transcript('t.jsonl', [160000]))), 'must remind at 160k with defaults: ' + text)

    # ---- hook: broken or missing logs -------------------------------------------------------------------------------------------

    def test_missing_or_broken_log_is_silent(self):
        lab = self.lab()
        r1 = lab.hook('check', lab.base / 'does-not-exist.jsonl')
        r2 = lab.hook('check', None)
        garbage = lab.base / 'garbage.jsonl'
        garbage.write_text('{no json\n[1,2]\n\x00\x01 junk\n', encoding='utf-8')
        r3 = lab.hook('check', garbage)
        r4 = lab.run('hook', 'check', stdin=b'{not json')
        r5 = lab.run('hook', 'check', stdin=json.dumps({'tool_name': 'Bash', 'tool_input': 'str', 'session_id': 's1', 'cwd': str(lab.root), 'transcript_path': 5}).encode())
        for r in (r1, r2, r3, r4, r5):
            self.assertFalse(marked(r), r)
            self.assertTrue(never_denies(r) or r[0] in (0, 2), r)
        for r in (r1, r2, r3):
            self.assertEqual(r[0], 0, r)
        self.assertEqual(lab.rules_of('context_watch:'), [])

    def test_compaction_after_last_turn_is_silent(self):
        lab = self.lab()
        p = lab.base / 'c.jsonl'
        write_rows(p, [asst('a', 200000), {'type': 'system', 'subtype': 'compact_boundary'}])
        self.assertFalse(marked(lab.hook('check', p)))

    def test_side_chain_turns_do_not_count(self):
        lab = self.lab()
        p = lab.base / 's.jsonl'
        write_rows(p, [asst('a', 120000), asst('b', 900000, side=True)])
        self.assertFalse(marked(lab.hook('check', p)))

    # ---- hook: Read counting ----------------------------------------------------------------------------------------------------

    def test_incomplete_last_line_is_not_read_then_counted(self):
        lab = self.lab()
        p = lab.base / 'i.jsonl'
        rows = [asst('a0', 150000), asst('r0', 160000, blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 100)]
        half = json.dumps(asst('r1', 160000, blocks=[tool_use('t2', 'Read')]))
        write_rows(p, rows, tail=half[:40])                                 # the second Read line is not finished
        a = lab.hook('check', p)
        self.assertTrue(marked(a))
        self.assertIn('Read 1', context_text(a))
        with open(p, 'w', encoding='utf-8', newline='\n') as f:             # finished now, and the context grew by 60k
            for r in rows + [asst('r1', 220000, blocks=[tool_use('t2', 'Read')])]:
                f.write(json.dumps(r) + '\n')
        b = lab.hook('check', p)
        self.assertTrue(marked(b))
        self.assertIn('Read 2', context_text(b))

    def test_shorter_log_is_counted_again_from_the_start(self):
        lab = self.lab()
        p = lab.base / 'sh.jsonl'
        write_rows(p, [asst('a0', 160000), asst('r0', blocks=[tool_use('t1', 'Read')]), asst('r1', blocks=[tool_use('t2', 'Read')]),
                       asst('r2', blocks=[tool_use('t3', 'Read')]), asst('pad', 160000), result_row('t1', 'x' * 500)])
        a = lab.hook('check', p)
        self.assertIn('Read 3', context_text(a))
        write_rows(p, [asst('n0', blocks=[tool_use('u1', 'Read')]), asst('n1', 230000)])      # a shorter log (rewritten session)
        b = lab.hook('check', p)
        self.assertTrue(marked(b))
        self.assertIn('Read 1', context_text(b))
        self.assertNotIn('Read 4', context_text(b))

    # ---- hook prompt: the old split-session note --------------------------------------------------------------------------------

    def test_plan_with_roles_loses_old_split_note_plan_without_roles_keeps_it(self):
        lab = self.lab()
        lab.hook('prompt', lab.transcript('t.jsonl', [900000]))
        self.assertEqual(lab.rules_of('split_session:'), [])
        lab2 = self.lab(roles=False)
        lab2.hook('prompt', lab2.transcript('t.jsonl', [900000]))
        self.assertEqual(lab2.rules_of('split_session:'), ['split_session:big'])

    # ---- handoff ----------------------------------------------------------------------------------------------------------------

    def make(self, lab, nxt='Giao tester viet test cho M1 roi chay kiem.'):
        return lab.run('track', 'handoff', 'make', 'P1', '--next', nxt)

    def test_make_writes_exactly_one_file_from_ledger_and_git(self):
        lab = self.lab()
        head = lab.head()
        before = lab.snapshot()
        rc, out, err = self.make(lab)
        ls = lines_of(out)
        self.assertEqual(rc, 0, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('DAT '), out)
        path = Path(ls[0].split(' ', 1)[1])
        self.assertTrue(path.is_file(), path)
        self.assertEqual(path, lab.root / '.onecrew' / 'handoff' / 'P1.json')
        rec = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(set(rec), {'v', 'plan', 'revision', 'plan_sha', 'commit', 'branch', 'facts', 'next', 'made', 'digest'})
        self.assertEqual((rec['v'], rec['plan'], rec['commit'], rec['next']), (1, 'P1', head, 'Giao tester viet test cho M1 roi chay kiem.'))
        self.assertEqual([m.get('id') for m in rec['facts']['milestones']], ['M1'])
        after = lab.snapshot()
        new = sorted(set(after) - set(before))
        changed = [k for k in before if before[k] != after.get(k) and 'violations' not in k and 'hook-state' not in k]
        self.assertEqual(new, [str(path)], new)
        self.assertEqual(changed, [])
        body = {k: v for k, v in rec.items() if k != 'digest'}
        self.assertEqual(rec['digest'], hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest())

    def test_show_accepts_and_writes_nothing(self):
        lab = self.lab()
        head = lab.head()
        self.assertEqual(self.make(lab)[0], 0)
        before = lab.snapshot()
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        after = lab.snapshot()
        self.assertEqual(rc, 0, (out, err))
        self.assertTrue(out.splitlines()[0].startswith('DAT P1 ' + head[:12]), out)
        self.assertIn('Giao tester viet test cho M1 roi chay kiem.', out)
        self.assertIn('M1', out)
        self.assertEqual(before, after, 'show must not write anything')

    def test_show_refuses_hand_edited_file(self):
        lab = self.lab()
        self.assertEqual(self.make(lab)[0], 0)
        path = lab.root / '.onecrew' / 'handoff' / 'P1.json'
        self.assertTrue(path.is_file())
        path.write_text(path.read_text(encoding='utf-8').replace('Giao tester viet test cho M1 roi chay kiem.', 'Viet tay.'), encoding='utf-8')
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        ls = lines_of(out)
        self.assertEqual(rc, 1, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('KHONG digest'), out)

    def test_show_refuses_after_another_commit(self):
        lab = self.lab()
        self.assertEqual(self.make(lab)[0], 0)
        (lab.root / 'moi.txt').write_bytes(b'x\n')
        lab.git('add', 'moi.txt')
        lab.git('commit', '-q', '-m', 'them')
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        ls = lines_of(out)
        self.assertEqual(rc, 1, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('KHONG commit'), out)

    def test_show_refuses_dirty_tree_and_make_refuses_dirty_tree(self):
        lab = self.lab()
        self.assertEqual(self.make(lab)[0], 0)
        (lab.root / 'ban.txt').write_bytes(b'chua commit\n')
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        ls = lines_of(out)
        self.assertEqual(rc, 1, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('KHONG dirty'), out)
        gone = lab.root / '.onecrew' / 'handoff' / 'P1.json'
        gone.unlink()
        rc, out, err = self.make(lab, 'khi cay ban')
        ls = lines_of(out)
        self.assertEqual(rc, 1, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('KHONG dirty'), out)
        self.assertFalse(gone.exists(), 'a refused make must not write the file')

    def test_dirty_check_looks_at_untracked_files_but_not_onecrew_dir(self):
        lab = self.lab()
        (lab.root / '.onecrew' / 'ghi-chu.txt').write_text('x', encoding='utf-8')
        self.assertEqual(self.make(lab)[0], 0, '.onecrew/ is not counted as dirty')
        sub = lab.root / 'sub' / 'deep'
        sub.mkdir(parents=True)
        (sub / 'moi.txt').write_text('x', encoding='utf-8')
        rc, out, err = self.make(lab)
        self.assertEqual(rc, 1, 'an untracked file in a new folder is dirty')
        self.assertTrue(lines_of(out)[0].startswith('KHONG dirty'), out)

    def test_show_refuses_when_contract_has_a_new_revision(self):
        lab = self.lab()
        self.assertEqual(self.make(lab)[0], 0)
        (lab.base / 'amend.py').write_text(AMEND, encoding='utf-8')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(lab.base / 'amend.py'), str(lab.root), str(lab.state)], env=lab.env, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=300)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        ls = lines_of(out)
        self.assertEqual(rc, 1, (out, err))
        self.assertEqual(len(ls), 1, out)
        self.assertTrue(ls[0].startswith('KHONG plan'), out)

    def test_make_refuses_bad_next_and_unknown_plan(self):
        lab = self.lab()
        results = [lab.run('track', 'handoff', 'make', 'P1', '--next', ''), lab.run('track', 'handoff', 'make', 'P1', '--next', '   '),
                   lab.run('track', 'handoff', 'make', 'P1', '--next', 'x' * 301), lab.run('track', 'handoff', 'make', 'NOPE', '--next', 'x')]
        self.assertEqual([r[0] for r in results], [2, 2, 2, 2], results)
        self.assertFalse((lab.root / '.onecrew' / 'handoff').exists() and any((lab.root / '.onecrew' / 'handoff').iterdir()))
        self.assertEqual(lab.run('track', 'handoff', 'make', 'P1', '--next', 'x' * 300)[0], 0, 'exactly 300 characters is allowed')

    def test_show_without_file_exit_2(self):
        lab = self.lab()
        self.assertEqual(lab.run('track', 'handoff', 'show', 'P1')[0], 2)

    def test_out_and_file_options(self):
        lab = self.lab()
        alt = lab.base / 'ra' / 'bg.json'
        alt.parent.mkdir()
        rc, out, err = lab.run('track', 'handoff', 'make', 'P1', '--next', 'bang --out', '--out', str(alt))
        self.assertEqual(rc, 0, (out, err))
        self.assertTrue(alt.is_file())
        self.assertFalse((lab.root / '.onecrew' / 'handoff' / 'P1.json').exists())
        rc2, out2, err2 = lab.run('track', 'handoff', 'show', 'P1', '--file', str(alt))
        self.assertEqual(rc2, 0, (out2, err2))
        self.assertTrue(out2.startswith('DAT P1 '), out2)

    # ---- cost -------------------------------------------------------------------------------------------------------------------

    def cost(self, lab, main, *extra):
        rc, out, err = lab.run('track', 'cost', '--file', str(main), '--json', *extra)
        try:
            j = json.loads(out)
        except Exception:
            j = {}
        return rc, j, out, err

    def price_file(self, lab, days_old=10, models=None):
        checked = (dt.date.today() - dt.timedelta(days=days_old)).isoformat()
        lab.plans_file('gia-mo-hinh.json', json.dumps({'checked': checked, 'models': models if models is not None else {
            'claude-opus-5-5': PRICE_OPUS, 'claude-sonnet-5-5': PRICE_SONNET}}))

    def test_cost_rows_and_total_match_hand_numbers(self):
        lab = self.lab()
        main = build_session(lab.base)
        self.price_file(lab)                                               # opus and sonnet priced, haiku not
        rc, j, out, err = self.cost(lab, main)
        self.assertEqual(rc, 0, (out, err))
        rows = {(r['role'], r['model']): r for r in j['rows']}
        self.assertEqual(set(rows), set(ROWS))
        for key, (usage, msgs, usd) in ROWS.items():
            for k, v in usage.items():
                self.assertEqual(rows[key][k], v, (key, k))
            self.assertEqual(rows[key]['msgs'], msgs, key)
            if key[1] == 'claude-haiku-5-5':
                self.assertIsNone(rows[key]['usd'], 'unpriced model: usd is null')
            else:
                self.assertAlmostEqual(rows[key]['usd'], usd, places=9, msg=str(key))
        self.assertAlmostEqual(j['total_usd'], TOTAL_NO_HAIKU, places=9)
        self.assertEqual(j['prices'], 'tep')
        self.assertFalse(any('bang gia cu' in w for w in j['warnings']), j['warnings'])

    def test_each_message_id_counts_once_and_sidechain_rows_are_out(self):
        lab = self.lab()
        main = build_session(lab.base)
        rc, j, out, err = self.cost(lab, main)
        rows = {(r['role'], r['model']): r for r in j.get('rows', [])}
        lead = rows.get(('lead', 'claude-opus-5-5')) or {}
        self.assertEqual((lead.get('msgs'), lead.get('out'), lead.get('in')), (1, 50, 100), 'duplicate m1: one message, the later copy wins; sidechain 7777 not counted')

    def test_cache_one_hour_and_five_minutes_priced_apart(self):
        lab = self.lab()
        main = build_session(lab.base)
        self.price_file(lab)
        rc, j, out, err = self.cost(lab, main)
        lead = {(r['role'], r['model']): r for r in j.get('rows', [])}.get(('lead', 'claude-opus-5-5')) or {}
        self.assertEqual((lead.get('cache_write_5m'), lead.get('cache_write_1h')), (500, 1500))
        # 500 * 5 + 1500 * 8 = 14500 per million; all as 5 minutes would be 2000 * 5 = 10000
        self.assertAlmostEqual(lead.get('usd', -1), 0.0161, places=9)

    def test_creation_without_split_counts_as_five_minutes(self):
        lab = self.lab()
        main = lab.base / 'ns.jsonl'
        write_rows(main, [asst('z1', usage={'input_tokens': 0, 'output_tokens': 0, 'cache_creation_input_tokens': 1000})])
        self.price_file(lab)
        rc, j, out, err = self.cost(lab, main)
        row = (j.get('rows') or [{}])[0]
        self.assertEqual((row.get('cache_write_5m'), row.get('cache_write_1h')), (1000, 0))
        self.assertAlmostEqual(row.get('usd', -1), 0.005, places=9)           # 1000 * 5 / 1e6

    def test_unpriced_model_says_no_price_and_stays_out_of_total(self):
        lab = self.lab()
        main = build_session(lab.base)
        self.price_file(lab)
        rc, out, err = lab.run('track', 'cost', '--file', str(main))
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('chua co gia', out)
        for role in ('back-end', 'doc-loc', 'lead'):
            self.assertIn(role, out)

    def test_stale_price_table_warns_after_60_days(self):
        lab = self.lab()
        main = build_session(lab.base)
        self.price_file(lab, days_old=59)
        self.assertFalse(any('bang gia cu' in w for w in self.cost(lab, main)[1].get('warnings', ['x'])))
        self.price_file(lab, days_old=61)
        rc, j, out, err = self.cost(lab, main)
        self.assertEqual(rc, 0, (out, err))
        self.assertTrue(any('bang gia cu' in w for w in j.get('warnings', [])), j.get('warnings'))

    def test_default_table_when_no_price_file(self):
        lab = self.lab()
        main = build_session(lab.base)
        rc, j, out, err = self.cost(lab, main)
        self.assertEqual(rc, 0, (out, err))
        self.assertEqual(j.get('prices'), 'mac-dinh')
        rows = {(r['role'], r['model']): r for r in j.get('rows', [])}
        self.assertAlmostEqual((rows.get(('doc-loc', 'claude-haiku-5-5')) or {}).get('usd', -1), 0.00045, places=9)
        self.assertAlmostEqual(j.get('total_usd', -1), TOTAL_ALL, places=9)

    def test_lead_tools_read_calls_and_chars(self):
        lab = self.lab()
        main = build_session(lab.base)
        rc, j, out, err = self.cost(lab, main)
        self.assertEqual((j.get('lead_tools') or {}).get('Read'), {'calls': 1, 'chars': 400})

    def test_plan_flag_reports_role_on_other_model(self):
        lab = self.lab()
        main = build_session(lab.base, with_viet=True, viet_model='claude-opus-5-5')     # contract says viet = sonnet
        rc, j, out, err = self.cost(lab, main, '--plan', 'P1')
        self.assertEqual(rc, 0, (out, err))
        hits = [w for w in j.get('warnings', []) if 'viet' in w]
        self.assertEqual(len(hits), 1, j.get('warnings'))
        self.assertFalse(any('back-end' in w for w in j.get('warnings', [])), 'back-end is not a role of the contract')
        rc0, j0, out0, err0 = self.cost(lab, main)
        self.assertFalse([w for w in j0.get('warnings', []) if 'viet' in w], 'without --plan there is no such warning')

    def test_plan_flag_quiet_when_role_runs_the_declared_model(self):
        lab = self.lab()
        main = build_session(lab.base, with_viet=True, viet_model='claude-sonnet-5-5')
        rc, j, out, err = self.cost(lab, main, '--plan', 'P1')
        self.assertEqual(rc, 0, (out, err))
        self.assertFalse([w for w in j.get('warnings', []) if 'viet' in w], j.get('warnings'))

    def test_cost_only_reads_and_missing_file_exits_2(self):
        lab = self.lab()
        main = build_session(lab.base)
        self.price_file(lab)
        before = lab.snapshot()
        rc, j, out, err = self.cost(lab, main, '--plan', 'P1')
        after = lab.snapshot()
        changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k) and 'violations' not in k}
        self.assertEqual(rc, 0, (out, err))
        self.assertTrue(j.get('rows'))
        self.assertEqual(changed, set(), 'track cost must not write')
        self.assertEqual(lab.run('track', 'cost', '--file', str(lab.base / 'does-not-exist.jsonl'))[0], 2)


# ---------------------------------------------------------------------------------------------------------------------------------------
# pure pieces with fixed numbers (the user-path tests above are the main proof)
# ---------------------------------------------------------------------------------------------------------------------------------------
class TestThuan(Base):
    def test_level(self):
        cw = self.mod('context_watch')
        self.assertEqual(cw.MARK, MARK)
        for args, want in [((149999,), None), ((150000,), 'low'), ((299999,), 'low'), ((300000,), 'high'), ((0,), None), ((-5,), None), (('300000',), None),
                           ((True, 1, 5), None), ((120000, 100000, 200000), 'low'), ((210000, 100000, 200000), 'high')]:
            with self.subTest(args=args):
                self.assertEqual(cw.level(*args), want)

    def test_thresholds_and_off(self):
        cw = self.mod('context_watch')
        d = self.tmp()
        (d / 'plans').mkdir()

        def thr(text):
            p = d / 'plans' / 'chi-phi.json'
            if text is None:
                p.unlink(missing_ok=True)
            else:
                p.write_text(text, encoding='utf-8')
            return tuple(cw.thresholds(d)), cw.off(d)
        for text, want, off in [(None, (150000, 300000), False), ('{"low": 100000, "high": 200000}', (100000, 200000), False),
                                ('\ufeff{"low": 100000, "high": 200000}', (100000, 200000), False), ('{"low": 100000}', (100000, 300000), False),
                                ('{"high": 100000}', (150000, 300000), False), ('{"low": 300000, "high": 150000}', (150000, 300000), False),
                                ('{"low": 0, "high": 200000}', (150000, 300000), False), ('{"low": true, "high": 200000}', (150000, 300000), False),
                                ('{"low": 100000, "high": 100000}', (150000, 300000), False), ('not json', (150000, 300000), False),
                                ('{"off": true}', (150000, 300000), True), ('{"off": 1}', (150000, 300000), False), ('{"off": "true"}', (150000, 300000), False)]:
            with self.subTest(text=text):
                self.assertEqual(thr(text), (want, off))

    def test_due(self):
        cw = self.mod('context_watch')
        for args, want in [(({}, 'low', 160000), True), (({'low': [1, 160000]}, 'low', 160000), False), (({'low': [1, 160000]}, 'low', 209999), False),
                           (({'low': [1, 160000]}, 'low', 210000), True), (({'low': [3, 100000]}, 'low', 900000), False), (({'low': [2, 100000]}, 'low', 150000), True),
                           (({'low': [3, 160000]}, 'high', 310000), True), (({'high': [1, 310000]}, 'high', 340000), False), (({'high': [2, 310000]}, 'high', 360000), True)]:
            with self.subTest(args=args):
                self.assertIs(cw.due(*args), want)

    def test_context_tokens(self):
        cw = self.mod('context_watch')
        d = self.tmp()
        cases = {'one': ([asst('a', 100010)], 100010), 'last': ([asst('a', 100010), asst('b', 200010)], 200010), 'side': ([asst('a', 100010), asst('b', 900010, side=True)], 100010),
                 'after': ([asst('a', 100010), {'type': 'system', 'subtype': 'compact_boundary'}], None), 'before': ([{'type': 'system', 'subtype': 'compact_boundary'}, asst('a', 120010)], 120010),
                 'none': ([result_row('t', 'x')], None),
                 'cache': ([asst('a', usage={'input_tokens': 10, 'cache_creation_input_tokens': 1000, 'cache_read_input_tokens': 2000, 'output_tokens': 4})], 3010)}
        for name, (rows, want) in cases.items():
            p = d / f'{name}.jsonl'
            write_rows(p, rows)
            with self.subTest(name=name):
                self.assertEqual(cw.context_tokens(p), want)
        self.assertIsNone(cw.context_tokens(d / 'missing.jsonl'))

    def test_tally_incremental(self):
        cw = self.mod('context_watch')
        d = self.tmp()
        base = [asst('m1', blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 500), asst('m2', blocks=[tool_use('t2', 'Bash')]),
                result_row('t2', [{'type': 'text', 'text': 'y' * 40}, {'type': 'text', 'text': 'z' * 10}])]
        full = {'calls': {'Read': 1, 'Bash': 1}, 'chars': {'Read': 500, 'Bash': 50}}
        p = d / 'a.jsonl'
        write_rows(p, base[:2])
        s1 = cw.tally(p)
        write_rows(p, base[2:], 'a')
        s2 = cw.tally(p, s1)
        self.assertEqual({k: s2[k] for k in ('calls', 'chars')}, full)
        self.assertEqual(s2['offset'], p.stat().st_size)
        s3 = cw.tally(p, s2)
        self.assertEqual(s3, s2, 'a log that did not grow changes nothing')
        write_rows(p, [asst('n1', blocks=[tool_use('u1', 'Read')]), result_row('u1', 'a' * 7)])
        s4 = cw.tally(p, s3)
        self.assertEqual({k: s4[k] for k in ('calls', 'chars')}, {'calls': {'Read': 1}, 'chars': {'Read': 7}}, 'a shorter log is recounted')
        q = d / 'b.jsonl'
        write_rows(q, base[:2], tail=json.dumps(base[2])[:30])
        s5 = cw.tally(q)
        self.assertEqual({k: s5[k] for k in ('calls', 'chars')}, {'calls': {'Read': 1}, 'chars': {'Read': 500}})
        self.assertLess(s5['offset'], q.stat().st_size, 'the unfinished line is not consumed')
        r = d / 'c.jsonl'
        write_rows(r, [asst('m1', blocks=[tool_use('t1', 'Read')]), asst('m1', blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 10),
                       asst('s', blocks=[tool_use('t9', 'Read')], side=True), result_row('t9', 'q' * 99, side=True), result_row('tZ', 'k' * 33)], tail='{broken\n')
        s6 = cw.tally(r)
        self.assertEqual({k: s6[k] for k in ('calls', 'chars')}, {'calls': {'Read': 1}, 'chars': {'Read': 10, '(khong ro)': 33}})

    def test_note(self):
        cw = self.mod('context_watch')
        st = {'calls': {'Read': 3}, 'chars': {}}
        low, high = cw.note('low', 160000, st), cw.note('high', 330000, st)
        for text, n in ((low, '160'), (high, '330')):
            self.assertIn(MARK, text)
            self.assertIn(n, text)
            self.assertIn('Read 3', text)
        self.assertNotIn('handoff make', low)
        self.assertIn('handoff make', high)

    def test_judge_and_digest(self):
        lh = self.mod('lead_handoff')

        def digest(rec):
            body = {k: v for k, v in rec.items() if k != 'digest'}
            return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()

        def rec(**kw):
            r = {'v': 1, 'plan': 'P1', 'revision': 1, 'plan_sha': 'a' * 64, 'commit': 'c' * 40, 'branch': 'claude/x', 'facts': {'latest_revision': 1, 'milestones': []},
                 'next': 'Giao tester viet test.', 'made': (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=60)).isoformat(timespec='seconds')}
            r.update({k: v for k, v in kw.items() if k != 'digest'})
            r['digest'] = kw['digest'] if 'digest' in kw else digest(r)
            return r
        head, led = 'c' * 40, {'revision': 1, 'latest_revision': 1}
        self.assertEqual(lh.digest_of(rec()), rec()['digest'])
        cases = [(rec(), head, [], led, 'ok'), (rec(v=2), head, [], led, 'shape'), (rec(next=''), head, [], led, 'shape'), (rec(next='x' * 301), head, [], led, 'shape'),
                 (rec(next='x' * 300), head, [], led, 'ok'), (rec(next='   '), head, [], led, 'shape'), (rec(revision='1'), head, [], led, 'shape'),
                 (dict(rec(), next='Viet tay.'), head, [], led, 'digest'), (rec(), 'd' * 40, [], led, 'commit'), (rec(), head, ['a.py'], led, 'dirty'),
                 (rec(), head, [], None, 'plan'), (rec(), head, [], {'revision': 2, 'latest_revision': 1}, 'plan'),
                 (rec(), head, [], {'revision': 1, 'latest_revision': 2}, 'plan'), (rec(), 'd' * 40, ['a.py'], led, 'commit'),
                 (dict(rec(), extra=1), head, [], led, 'shape'), ('not a dict', head, [], led, 'shape')]
        for i, (r, h, d, ledger, want) in enumerate(cases):
            with self.subTest(case=i):
                self.assertEqual(lh.judge(r, h, list(d), ledger), want)

    def test_price_usd_and_aggregate(self):
        cr = self.mod('cost_report')
        table = {'claude-opus-5-5': PRICE_OPUS, 'claude-sonnet-5-5': PRICE_SONNET}
        self.assertEqual(cr.price_of(table, 'claude-opus-5-5'), PRICE_OPUS)
        self.assertEqual(cr.price_of(table, 'claude-sonnet-5-5-20261201'), PRICE_SONNET)
        self.assertIsNone(cr.price_of(table, 'claude-sonnet-5-50'))
        self.assertIsNone(cr.price_of(table, 'unknown'))
        self.assertIsNone(cr.price_of(table, ''))
        longer = dict(table, **{'claude-opus-5-5-fast': {'in': 1, 'out': 1, 'cache_read': 1, 'cache_write_5m': 1, 'cache_write_1h': 1}})
        self.assertEqual(cr.price_of(longer, 'claude-opus-5-5-fast-x')['in'], 1, 'the longest key wins')
        million = {'in': 10 ** 6, 'out': 10 ** 6, 'cache_read': 10 ** 6, 'cache_write_5m': 10 ** 6, 'cache_write_1h': 10 ** 6}
        self.assertAlmostEqual(cr.usd(million, PRICE_OPUS), 37.2, places=9)            # 4 + 20 + 0.2 + 5 + 8
        self.assertAlmostEqual(cr.usd(dict.fromkeys(million, 0), PRICE_HAIKU), 0.0, places=12)
        self.assertAlmostEqual(cr.usd(million, PRICE_HAIKU), 0.935, places=9)           # 0.1 + 0.5 + 0.01 + 0.125 + 0.2
        main = build_session(self.tmp())
        got = {(r['role'], r['model']): r for r in cr.aggregate(main)}
        self.assertEqual(set(got), set(ROWS))
        for key, (usage, msgs, _usd) in ROWS.items():
            for k, v in usage.items():
                self.assertEqual(got[key][k], v, (key, k))
            self.assertEqual(got[key]['msgs'], msgs)

    def test_read_prices_default_and_file(self):
        cr = self.mod('cost_report')
        d = self.tmp()
        table, source, checked = cr.read_prices(d)
        self.assertEqual(source, 'mac-dinh')
        for model, p in (('claude-opus-5-5', PRICE_OPUS), ('claude-sonnet-5-5', PRICE_SONNET), ('claude-haiku-5-5', PRICE_HAIKU)):
            for k, v in p.items():
                self.assertAlmostEqual(table[model][k], v, places=9, msg=f'{model} {k}')
        (d / 'plans').mkdir()
        day = (dt.date.today() - dt.timedelta(days=5)).isoformat()
        (d / 'plans' / 'gia-mo-hinh.json').write_text(json.dumps({'checked': day, 'models': {'claude-opus-5-5': PRICE_OPUS}}), encoding='utf-8')
        table2, source2, checked2 = cr.read_prices(d)
        self.assertEqual(source2, 'tep')
        self.assertEqual(list(table2), ['claude-opus-5-5'])
        self.assertIn(day, str(checked2))


# ---------------------------------------------------------------------------------------------------------------------------------------
# review round: the context line beside another line, plan names, the handoff of another plan, tracked files under .onecrew/
# ---------------------------------------------------------------------------------------------------------------------------------------
class TestReview(Base):
    def test_context_line_is_written_beside_a_logged_line_of_the_same_call(self):
        lab = self.lab(mode='log')
        p = lab.transcript('t.jsonl', [160000])
        event = {'session_id': 's1', 'cwd': str(lab.root), 'hook_event_name': 'PreToolUse', 'permission_mode': 'default', 'tool_name': 'Edit',
                 'tool_input': {'file_path': str(lab.root / 'outside.txt'), 'old_string': 'a', 'new_string': 'b'}, 'tool_use_id': 'toolu_cp45_log1', 'transcript_path': str(p)}
        rc, out, err = lab.run('hook', 'check', stdin=json.dumps(event).encode('utf-8'))
        self.assertEqual(rc, 0, (out, err))
        mine = [v for v in lab.violations() if v.get('tool_use_id') == 'toolu_cp45_log1']
        self.assertTrue(any(v.get('event') == 'logged' for v in mine), mine)
        self.assertEqual([v.get('rule') for v in mine if str(v.get('rule')).startswith('context_watch:')], ['context_watch:low'], mine)
        self.assertTrue(MARK in out + err, out)
        event['tool_use_id'] = 'toolu_cp45_log2'
        rc, out, err = lab.run('hook', 'check', stdin=json.dumps(event).encode('utf-8'))
        self.assertFalse(MARK in out + err, 'the counter moved once: the same size does not remind again')

    def test_make_refuses_a_plan_name_that_is_not_a_file_name(self):
        lab = self.lab()
        for name in ('a:b', 'a?b', 'a|b', 'x.', 'a/b'):
            rc, out, err = lab.run('track', 'handoff', 'make', name, '--next', 'x')
            self.assertEqual(rc, 2, (name, out, err))
        self.assertFalse((lab.root / '.onecrew' / 'handoff').exists() and any((lab.root / '.onecrew' / 'handoff').iterdir()))

    def test_show_refuses_a_handoff_of_another_plan(self):
        lab = self.lab()
        lh = self.mod('lead_handoff')
        self.assertEqual(lab.run('track', 'handoff', 'make', 'P1', '--next', 'Giao tester.')[0], 0)
        path = lab.root / '.onecrew' / 'handoff' / 'P1.json'
        rec = json.loads(path.read_text(encoding='utf-8'))
        rec['plan'] = 'Q9'
        rec['digest'] = lh.digest_of(rec)
        other = lab.base / 'q9.json'
        other.write_text(json.dumps(rec), encoding='utf-8')
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1', '--file', str(other))
        self.assertEqual((rc, lines_of(out)), (1, ['KHONG plan']), (out, err))

    def test_repeated_call_and_result_rows_are_not_counted_again(self):
        lab = self.lab()
        p = lab.transcript('t.jsonl', [160000], extra=[asst('r0', blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 300)])
        a = lab.hook('check', p)
        self.assertIn('Read 1', context_text(a))
        self.assertIn('300', context_text(a))
        write_rows(p, [asst('r0b', blocks=[tool_use('t1', 'Read')]), result_row('t1', 'x' * 300), asst('b9', 215000)], 'a')
        b = lab.hook('check', p)
        self.assertTrue(marked(b), 'a 50k rise reminds again')
        self.assertIn('Read 1', context_text(b))
        self.assertNotIn('Read 2', context_text(b))
        self.assertIn('300', context_text(b))
        self.assertNotIn('600', context_text(b))

    def test_an_old_call_repeated_after_more_than_300_calls_is_not_counted_again(self):
        lab = self.lab()
        many = [asst(f'm{i}', blocks=[tool_use(f'u{i}', 'Read')]) for i in range(305)]
        p = lab.transcript('t.jsonl', [160000], extra=many)
        a = lab.hook('check', p)
        self.assertIn('Read 305', context_text(a))
        write_rows(p, [asst('again', blocks=[tool_use('u0', 'Read')]), asst('b9', 215000)], 'a')
        b = lab.hook('check', p)
        self.assertTrue(marked(b))
        self.assertIn('Read 305', context_text(b))
        self.assertNotIn('Read 306', context_text(b))

    def test_parallel_hooks_of_one_session_write_one_line_for_one_size(self):
        lab = self.lab()
        p = lab.transcript('t.jsonl', [160000])
        procs = []
        for i in range(6):
            event = {'session_id': 's1', 'cwd': str(lab.root), 'hook_event_name': 'PreToolUse', 'permission_mode': 'default', 'tool_name': 'Bash',
                     'tool_input': {'command': 'echo hi'}, 'tool_use_id': f'toolu_cp45_par{i}', 'transcript_path': str(p)}
            cmd = [sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(lab.root), '--state-root', str(lab.state), 'hook', 'check']
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=lab.env, cwd=lab.root)
            proc.stdin.write(json.dumps(event).encode('utf-8'))
            proc.stdin.close()                                              # all six are started before any is waited for
            procs.append(proc)
        for proc in procs:
            proc.stdout.read(), proc.stderr.read()
            self.assertEqual(proc.wait(timeout=120), 0)
            proc.stdout.close(), proc.stderr.close()
        lines = lab.rules_of('context_watch:')
        self.assertEqual(lines, ['context_watch:low'], 'one line for one context size, however many hooks run at once')

    def test_one_message_id_in_the_lead_and_a_helper_log_is_paid_once(self):
        lab = self.lab()
        main = build_session(lab.base)
        sub = main.parent / 'sid1' / 'subagents'
        # the helper log repeats the lead's message m2 (sonnet, 10 in / 5 out): it must not be paid twice
        write_rows(sub / 'agent-a5.jsonl', [asst('m2', model='claude-sonnet-5-5', side=True, usage={'input_tokens': 10, 'output_tokens': 5})])
        (sub / 'agent-a5.meta.json').write_text(json.dumps({'agentType': 'dup', 'model': 'claude-sonnet-5-5'}), encoding='utf-8')
        rc, out, err = lab.run('track', 'cost', '--file', str(main), '--json')
        self.assertEqual(rc, 0, (out, err))
        j = json.loads(out)
        rows = {(r['role'], r['model']): r for r in j['rows']}
        self.assertNotIn(('dup', 'claude-sonnet-5-5'), rows, 'the lead was read first: the id stays with the lead')
        self.assertEqual(rows[('lead', 'claude-sonnet-5-5')]['msgs'], 1)
        self.assertEqual(sum(r['msgs'] for r in j['rows']), 5)

    def test_a_tracked_file_under_onecrew_that_changes_is_dirty(self):
        lab = self.lab()
        keep = lab.root / '.onecrew' / 'keep.txt'
        keep.write_text('one\n', encoding='utf-8')
        lab.git('add', '-f', '.onecrew/keep.txt')
        lab.git('commit', '-q', '-m', 'track keep')
        self.assertEqual(lab.run('track', 'handoff', 'make', 'P1', '--next', 'Giao tester.')[0], 0, 'untracked files under .onecrew/ do not make the tree dirty')
        keep.write_text('two\n', encoding='utf-8')
        rc, out, err = lab.run('track', 'handoff', 'show', 'P1')
        self.assertEqual((rc, lines_of(out)), (1, ['KHONG dirty']), (out, err))

    @unittest.skipUnless(os.name == 'nt', 'byte-range locks that deny reads are a Windows behaviour')
    def test_a_log_that_cannot_be_read_gives_no_reminder_line_or_counter(self):
        import msvcrt
        lab = self.lab()
        p = lab.base / 'locked.jsonl'
        write_rows(p, [{'type': 'user', 'sessionId': 's1', 'message': {'role': 'user', 'content': 'x' * 700000}}, asst('a0', 160000)])
        self.assertGreater(p.stat().st_size, 600 * 1024, 'bigger than 512 KiB: a tail reader never touches the first bytes')
        f = open(p, 'rb+')
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 16)                      # the first 16 bytes cannot be read by another process

        def release():
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 16)
            finally:
                f.close()
        self.addCleanup(release)
        r = lab.hook('check', p)
        self.assertEqual(r[0], 0, r)
        self.assertFalse(marked(r), r)
        self.assertEqual(lab.rules_of('context_watch:'), [])
        state_path = lab.root / '.onecrew' / 'hook-state.json'
        state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
        self.assertTrue(all('cw' not in v and 'cw_tally' not in v for v in state.values() if isinstance(v, dict)), state)


if __name__ == '__main__':
    unittest.main()
