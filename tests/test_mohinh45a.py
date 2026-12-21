"""MOHINH45A: the lead file, the override files, `engine-role apply`, `init --lead-agent`, the doctor line and the SubagentStop rule.

TestPure: the text rules. TestDienTap walks the user's path on a temporary repository with its own temporary ledger: apply writes the files,
init --lead-agent writes the key and the hook into settings.local.json, the hook reads a SubagentStop payload from stdin, doctor and plan lint speak."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from onecrew.ledger import LedgerError          # noqa: E402
from onecrew.v2 import assignment, lead_role         # noqa: E402

SONNET, HAIKU, OPUS = 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-5'
KET_QUA = 'Kết quả:'
AGENTS = '.claude/agents'
ALL = sorted(f'{AGENTS}/{n}' for n in ('Explore.md', 'general-purpose.md', 'onecrew-lead.md', 'soat.md', 'viet.md'))


class TestPure(unittest.TestCase):
    def test_result_line(self):
        for text, want in (('Kết quả: Xong.\nchi tiết', True), ('\n\nKết quả: ok', True), ('Ket qua: ok', False), ('Kết quả:', False), ('Xong.\nKết quả: ok', False),
                           ('**Kết quả:** ok', False), (None, False), (5, False), ('  Kết quả: ok', True), ('Kết quả: ' + 'x' * 300, True), ('Kết quả: ' + 'x' * 301, False)):
            self.assertIs(lead_role.has_result_line(text), want, repr(text)[:40])

    def test_stop_decision(self):
        self.assertEqual([lead_role.stop_decision('xong', n) for n in (0, 1, 2, 3)], ['block', 'block', 'pass', 'pass'])
        self.assertEqual(lead_role.stop_decision('Kết quả: ok', 0), 'pass')
        self.assertEqual(lead_role.stop_decision(None, 0), 'pass')

    def test_lead_file_has_no_tools_line_and_four_denied_tools(self):
        text = lead_role.lead_file('P1', {'model': OPUS})
        head = text.split('---')[1]
        self.assertIn('disallowedTools: Edit, Write, MultiEdit, NotebookEdit', head)
        self.assertNotIn('\ntools:', head)
        self.assertTrue(text.endswith('<!-- onecrew:generated P1 -->\n'))

    def test_override_file_reads_only_with_the_helper_model(self):
        text = lead_role.override_file('P1', 'Explore', {'model': OPUS})
        self.assertIn('tools: Read, Glob, Grep', text)
        self.assertIn('model: ' + SONNET, text)
        self.assertIn('model: ' + HAIKU, lead_role.override_file('P1', 'Explore', {'model': OPUS, 'helper_model': HAIKU}))

    def test_lead_key_is_checked_and_kept_as_declared(self):
        base = {'guide': 'g', 'roles': [], 'models': [OPUS, HAIKU]}
        self.assertNotIn('lead', assignment.normalize(dict(base)))
        self.assertEqual(assignment.normalize(dict(base, lead={'model': OPUS}))['lead'], {'model': OPUS})
        for bad in ('opus', {}, {'model': OPUS, 'x': 1}, {'model': 'claude-la-9'}, {'model': OPUS, 'helper_model': SONNET}, {'helper_model': HAIKU}, None):
            with self.assertRaises(LedgerError, msg=repr(bad)) as caught:
                assignment.normalize(dict(base, lead=bad))
            self.assertIn('assignment.lead', str(caught.exception))

    def test_role_model_missing_only_with_a_lead(self):
        role = {'name': 'viet', 'description': 'd', 'prompt': 'p'}
        codes = lambda block: [c for c, _ in assignment.lint_warnings({'assignment': block})]
        self.assertIn('role_model_missing', codes({'guide': 'g', 'roles': [role], 'lead': {'model': OPUS}}))
        self.assertNotIn('role_model_missing', codes({'guide': 'g', 'roles': [role]}))
        self.assertNotIn('role_model_missing', codes({'guide': 'g', 'roles': [dict(role, model=SONNET)], 'lead': {'model': OPUS}}))
        self.assertNotIn('role_model_missing', codes({'guide': 'g', 'roles': [dict(role, engine='codex', model='gpt-6-astra')], 'lead': {'model': OPUS}}))

    def test_clash(self):
        self.assertEqual(lead_role.clash(['viet', 'explore', 'general-purpose', 'onecrew-lead']), ['explore', 'general-purpose', 'onecrew-lead'])


DRIVER = r'''import datetime as dt, json, subprocess, sys
from pathlib import Path
from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, namespaces, active_plan as ap
base, lead, kind, mode = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
root, state = base / 'project', base / 'state'
root.mkdir(parents=True)
def git(*a): subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@l')
(root / 'a.txt').write_text('one\n'); git('add', '.'); git('commit', '-q', '-m', 'base')
S, H, O = 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-5'
roles = [{'name': 'viet', 'description': 'Viet ma.', 'tools': ['Read', 'Edit', 'Write', 'Bash'], 'model': S, 'prompt': 'p'},
         {'name': 'soat', 'description': 'Soat.', 'tools': ['Read', 'Glob', 'Grep'], 'model': O, 'prompt': 'p'}]
if kind == 'clash': roles.append({'name': 'general-purpose', 'description': 'Trung ten.', 'tools': ['Read'], 'model': S, 'prompt': 'p'})
block = {'guide': 'g', 'models': [H, S, O], 'max_usd': 1, 'max_tokens': 1000, 'roles': roles}
if lead == 'full': block['lead'] = {'model': O, 'helper_model': H}
if lead == 'min': block['lead'] = {'model': O}
c = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
     'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']}, 'assumptions': [], 'confidence': 'high', 'unknowns': []},
     'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'there'}], 'output': ['The sample exists'],
     'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'], 'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
     'milestones': [{'id': 'M1', 'title': 'M1', 'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print(1)']}}, 'covers': ['O1']}],
     'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None, 'assignment': block,
     'authority': {'apply_to_project': False, 'auto_accept': [], 'branch_at': 'pinned_head', 'commands': False, 'edit': True, 'edit_tests': False, 'granted_actions': [], 'local_branches': [], 'self_decide': [], 'unconfined_commands': False},
     'presentation': {'request': 'Sua mot dong chu.', 'user_sees': ['Co dong chu moi.'], 'acceptance_steps': ['Ban xem bang gop luc phat hanh.'], 'not_doing': 'Khong doi mau.', 'guard': 'May kiem tep.', 'risk': ['Khong co.']}}
(state / 'plans').mkdir(parents=True); (state / 'plans' / 'owner-rules.md').write_text('R1. x\n', encoding='utf-8')
ledger = Ledger(root, state)
plans.propose(ledger, 'P1', c, 'claude')
with ledger.transaction() as conn: st = plans.derive(ledger, conn, 'P1')
anchor, sha = st['selector'], st['revisions'][1]['sha']
now = dt.datetime.now(dt.timezone.utc)
doc = {'schema_version': 1, 'plan': 'P1', 'anchor': anchor, 'revision': 1, 'plan_sha': sha, 'status': 'approved', 'pending_revision': None, 'anchor_task': st['task_id'],
       'waiting': {'receipt_without_verdict': [], 'open_questions': [], 'run_in_progress': []}, 'mode': mode, 'title': 'Sample', 'output': c['output'], 'owned': c['scope']['owned'],
       'non_goals': c['non_goals'], 'frozen_tests': [], 'bash_deny': list(ap.DEFAULT_BASH_DENY), 'protected': list(ap.DEFAULT_PROTECTED) + [str(state / 'plans'), str(state)],
       'scratch': [], 'budget': c['budget'], 'attention': c['attention'], 'milestones': [{'id': 'M1', 'title': 'M1', 'state': 'pending', 'verifier': c['milestones'][0]['verifier'], 'runs': 0, 'repairs_left': 1, 'last_result': None}],
       'prompt_keywords': [], 'project': str(root.resolve()), 'state_root': str(state.resolve()), 'exported_at': now.isoformat(), 'expires': (now + dt.timedelta(hours=24)).isoformat()}
ap._write(namespaces.active_file(ledger, anchor), doc); ap._write(ap.project_file(root), doc)
print(json.dumps({'root': str(root), 'state': str(state)}))
'''


class Lab:
    """A temporary git repository, a temporary ledger with plan P1 (with or without a `lead` key) and a fake installed `onecrew` for init."""
    def __init__(self, lead='full', kind='std', mode='enforce'):
        self.base = Path(tempfile.mkdtemp(prefix='mohinh45a-'))
        home = self.base / 'env'
        for sub in ('home', 'local', 'roaming', 'tmp', 'bin'): (home / sub).mkdir(parents=True)
        (home / 'bin' / 'onecrew.exe').write_bytes(b'MZ')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
        path = os.pathsep.join([str(home / 'bin'), str(Path(sys.executable).parent), env.get('PATH', '')])
        env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HOME=str(home / 'home'), USERPROFILE=str(home / 'home'), LOCALAPPDATA=str(home / 'local'),
                   APPDATA=str(home / 'roaming'), TEMP=str(home / 'tmp'), TMP=str(home / 'tmp'), GIT_CONFIG_NOSYSTEM='1', PATH=path, PYTHONPATH=str(ROOT))
        self.env = env
        driver = self.base / 'driver.py'
        driver.write_text(DRIVER, encoding='utf-8')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(driver), str(self.base / 'x'), lead, kind, mode], env=env, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=300)
        if done.returncode: raise RuntimeError('lab: ' + (done.stdout + done.stderr)[-400:])
        info = json.loads(done.stdout.strip().splitlines()[-1])
        self.root, self.state = Path(info['root']), Path(info['state'])

    def run(self, *tail, stdin=None):
        head = [sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(self.root), '--state-root', str(self.state)]
        done = subprocess.run([*head, *tail], input=stdin, capture_output=True, env=self.env, cwd=self.root, timeout=180)
        return done.returncode, done.stdout.decode('utf-8', 'replace'), done.stderr.decode('utf-8', 'replace')

    def stop(self, agent, kind, text, active=False, event='SubagentStop'):
        payload = {'session_id': 's1', 'cwd': str(self.root), 'hook_event_name': event, 'permission_mode': 'default', 'stop_hook_active': active, 'last_assistant_message': text}
        if agent: payload['agent_id'] = agent
        if kind: payload['agent_type'] = kind
        return self.run('hook', 'background', stdin=json.dumps(payload, ensure_ascii=False).encode('utf-8'))

    def stop_rows(self):
        path = self.root / '.onecrew' / 'violations.jsonl'
        rows = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()] if path.exists() else []
        return [r for r in rows if r.get('rule') == 'subagent_stop:no_result']

    def agents(self):
        folder = self.root / AGENTS
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def text(self, name):
        return (self.root / AGENTS / name).read_bytes().decode('utf-8')

    def settings(self):
        path = self.root / '.claude' / 'settings.local.json'
        return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else None

    def close(self):
        import shutil
        shutil.rmtree(self.base, ignore_errors=True)


def front(text):
    head, _, _ = text[4:].partition('\n---\n')
    return dict(line.partition(':')[::2] for line in head.split('\n') if ':' in line)


def stop_entries(settings):
    return [e for e in ((settings or {}).get('hooks') or {}).get('SubagentStop', [])
            if any(isinstance(h, dict) and (h.get('args') or [])[-2:] == ['hook', 'background'] for h in e.get('hooks') or [])]


class TestDienTap(unittest.TestCase):
    def lab(self, **kw):
        lab = Lab(**kw)
        self.addCleanup(lab.close)
        return lab

    def test_apply_writes_the_four_kinds_and_is_idempotent(self):
        lab = self.lab()
        rc, out, err = lab.run('engine-role', 'apply', 'P1')
        value = json.loads(out)
        self.assertEqual(rc, 0, out + err)
        self.assertEqual(value['written'], ALL)
        self.assertEqual(value['unchanged'], [])
        lead = front(lab.text('onecrew-lead.md'))
        self.assertEqual(lead['disallowedTools'].strip(), 'Edit, Write, MultiEdit, NotebookEdit')
        self.assertNotIn('tools', lead)
        self.assertEqual(lead['model'].strip(), OPUS)
        for name in ('Explore', 'general-purpose'):
            fm = front(lab.text(name + '.md'))
            self.assertEqual((fm['tools'].strip(), fm['model'].strip()), ('Read, Glob, Grep', HAIKU))
        self.assertEqual(front(lab.text('viet.md'))['tools'].strip(), 'Read, Edit, Write, Bash')
        self.assertTrue(all(lab.text(n).endswith('<!-- onecrew:generated P1 -->\n') and '\r' not in lab.text(n) for n in lab.agents()))
        before = {n: lab.text(n) for n in lab.agents()}
        rc, out, _ = lab.run('engine-role', 'apply', 'P1')
        again = json.loads(out)
        self.assertEqual((rc, again['written'], again['unchanged']), (0, [], ALL))
        self.assertEqual({n: lab.text(n) for n in lab.agents()}, before)
        exclude = (lab.root / '.git' / 'info' / 'exclude').read_text(encoding='utf-8').splitlines()
        self.assertEqual(exclude.count('/.claude/agents/'), 1)
        status = subprocess.run(['git', '-C', str(lab.root), 'status', '--porcelain', '--untracked-files=all'], capture_output=True, text=True, env=lab.env).stdout
        self.assertEqual([x for x in status.splitlines() if '.onecrew/' not in x], [])

    def test_apply_writes_back_a_marked_file_with_other_content_and_default_helper(self):
        lab = self.lab(lead='min')
        lab.run('engine-role', 'apply', 'P1')
        self.assertIn('model: ' + SONNET, lab.text('Explore.md'))
        good = lab.text('viet.md')
        (lab.root / AGENTS / 'viet.md').write_text(lead_role.mark_line('P1') + '\nrac\n', encoding='utf-8', newline='')
        rc, out, _ = lab.run('engine-role', 'apply', 'P1')
        self.assertEqual((rc, json.loads(out)['written']), (0, [f'{AGENTS}/viet.md']))
        self.assertEqual(lab.text('viet.md'), good)

    def test_apply_refuses_without_writing(self):
        lab = self.lab()
        (lab.root / AGENTS).mkdir(parents=True)
        (lab.root / AGENTS / 'Explore.md').write_text('cua toi\n', encoding='utf-8', newline='')
        rc, out, _ = lab.run('engine-role', 'apply', 'P1')
        self.assertEqual((rc, 'error' in json.loads(out), lab.agents(), lab.text('Explore.md')), (2, True, ['Explore.md'], 'cua toi\n'))
        for kwargs, name in (({'lead': 'none'}, 'P1'), ({}, 'P9'), ({'kind': 'clash'}, 'P1')):
            other = self.lab(**kwargs)
            rc, out, _ = other.run('engine-role', 'apply', name)
            self.assertEqual((rc, other.agents(), (other.root / '.claude').exists()), (2, [], False), kwargs)

    def test_init_lead_agent_writes_the_key_and_the_hook_and_keeps_the_rest(self):
        lab = self.lab()
        lab.run('engine-role', 'apply', 'P1')
        (lab.root / '.claude').mkdir(exist_ok=True)
        user = {'env': {'X': '1'}, 'permissions': {'allow': ['Bash(ls:*)']},
                'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'echo hi'}]}],
                          'SubagentStop': [{'hooks': [{'type': 'command', 'command': 'echo ben-thu-ba'}]}]}}
        path = lab.root / '.claude' / 'settings.local.json'
        path.write_text(json.dumps(user), encoding='utf-8')
        rc, out, err = lab.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertIn(rc, (0, 1), out + err)
        s = lab.settings()
        self.assertEqual(s['agent'], 'onecrew-lead')
        self.assertEqual(len(stop_entries(s)), 1)
        self.assertEqual(s['env'], {'X': '1'})
        self.assertIn('Bash(ls:*)', s['permissions']['allow'])
        self.assertTrue(any(h.get('command') == 'echo ben-thu-ba' for e in s['hooks']['SubagentStop'] for h in e['hooks']))
        self.assertTrue(any(h.get('command') == 'echo hi' for e in s['hooks']['PreToolUse'] for h in e['hooks']))
        first = path.read_bytes()
        lab.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertEqual(path.read_bytes(), first)
        lab.run('init', '--yes', '--lang', 'vi')                    # a later init without the flag takes nothing away
        s = lab.settings()
        self.assertEqual((s['agent'], len(stop_entries(s))), ('onecrew-lead', 1))

    def test_init_without_the_flag_adds_nothing_and_the_flag_refuses_unsafe_cases(self):
        lab = self.lab()
        lab.run('engine-role', 'apply', 'P1')
        lab.run('init', '--yes', '--lang', 'vi')
        s = lab.settings()
        self.assertNotIn('agent', s)
        self.assertNotIn('SubagentStop', s['hooks'])
        missing = self.lab()
        rc, _, _ = missing.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertEqual((rc, missing.settings()), (2, None))
        shared = self.lab()
        shared.run('engine-role', 'apply', 'P1')
        rc, _, _ = shared.run('init', '--yes', '--lang', 'vi', '--lead-agent', '--shared')
        self.assertEqual((rc, shared.settings(), (shared.root / '.claude' / 'settings.json').exists()), (2, None, False))
        foreign = self.lab()
        foreign.run('engine-role', 'apply', 'P1')
        path = foreign.root / '.claude' / 'settings.local.json'
        path.parent.mkdir(exist_ok=True)
        path.write_text('{"agent": "cua-toi"}', encoding='utf-8')
        rc, _, _ = foreign.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertEqual((rc, path.read_text(encoding='utf-8')), (2, '{"agent": "cua-toi"}'))

    def test_doctor_warns_until_the_file_and_the_key_are_there(self):
        lab = self.lab()
        _, out, _ = lab.run('doctor')
        lines = [x for x in out.splitlines() if '[lead-agent]' in x]
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith('WARN'))
        lab.run('engine-role', 'apply', 'P1')
        _, out, _ = lab.run('doctor')
        lines = [x for x in out.splitlines() if '[lead-agent]' in x]
        self.assertEqual(len(lines), 1)
        self.assertIn('agent', lines[0])
        lab.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        _, out, _ = lab.run('doctor')
        self.assertEqual([x for x in out.splitlines() if '[lead-agent]' in x], [])
        _, out, _ = self.lab(lead='none').run('doctor')
        self.assertEqual([x for x in out.splitlines() if '[lead-agent]' in x], [])

    def test_subagent_stop_blocks_twice_per_agent_then_lets_go(self):
        lab = self.lab()
        got = [lab.stop('a1', 'viet', 'da xong') for _ in range(3)]
        self.assertEqual([g[0] for g in got], [2, 2, 0])
        self.assertIn('[vai-ket-qua]', got[0][2])
        self.assertIn(KET_QUA, got[0][2])
        self.assertEqual(len(lab.stop_rows()), 3)
        other = self.lab()
        order = [other.stop('a1', 'viet', 'x')[0], other.stop('a1', 'viet', 'x')[0], other.stop('a2', 'soat', 'x')[0], other.stop('a1', 'viet', 'x')[0], other.stop('a2', 'soat', 'x')[0]]
        self.assertEqual(order, [2, 2, 2, 0, 2])
        active = self.lab()
        self.assertEqual([active.stop('a1', 'viet', 'x', active=True)[0] for _ in range(3)], [2, 2, 0])
        mixed = self.lab()
        self.assertEqual([mixed.stop('a1', 'viet', 'x')[0], mixed.stop('a1', 'viet', 'Kết quả: ok\nđủ')[0], mixed.stop('a1', 'viet', 'x')[0]], [2, 0, 2])
        self.assertEqual(len(mixed.stop_rows()), 2)

    def test_subagent_stop_lets_go_when_the_count_cannot_be_saved(self):
        lab = self.lab()
        (lab.root / '.onecrew' / 'subagent-stop').write_text('not a folder', encoding='utf-8')
        self.assertEqual([lab.stop('a1', 'viet', 'x')[0] for _ in range(3)], [0, 0, 0])

    def test_subagent_stop_count_is_one_file_per_block_and_survives_other_state(self):
        lab = self.lab()
        self.assertEqual(lab.stop('a1', 'viet', 'x')[0], 2)
        (lab.root / '.onecrew' / 'hook-state.json').write_text('{}', encoding='utf-8')      # the shared state file is no part of the count
        self.assertEqual([lab.stop('a1', 'viet', 'x')[0], lab.stop('a1', 'viet', 'x')[0]], [2, 0])
        self.assertEqual(len(list((lab.root / '.onecrew' / 'subagent-stop').iterdir())), 2)

    def test_init_after_lead_agent_does_not_double_the_hooks_when_settings_json_has_them(self):
        lab = self.lab()
        lab.run('init', '--yes', '--lang', 'vi', '--shared')
        lab.run('engine-role', 'apply', 'P1')
        rc, out, err = lab.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertIn(rc, (0, 1), out + err)
        local = lab.settings()
        self.assertEqual((local['agent'], list(local['hooks'])), ('onecrew-lead', ['SubagentStop']))
        first = (lab.root / '.claude' / 'settings.local.json').read_bytes()
        lab.run('init', '--yes', '--lang', 'vi')
        self.assertEqual((lab.root / '.claude' / 'settings.local.json').read_bytes(), first)

    def test_lead_agent_step_changes_only_the_agent_key_and_the_subagent_stop_entry(self):
        lab = self.lab()
        lab.run('engine-role', 'apply', 'P1')
        lab.run('init', '--yes', '--lang', 'vi')
        path = lab.root / '.claude' / 'settings.local.json'
        user = lab.settings()
        user['env'] = {'X': '1'}
        user['hooks']['SubagentStop'] = [{'hooks': [{'type': 'command', 'command': 'echo ben-thu-ba'}]}]
        path.write_text(json.dumps(user), encoding='utf-8')
        before = lab.settings()
        rc, out, err = lab.run('init', '--yes', '--lang', 'vi', '--lead-agent')
        self.assertIn(rc, (0, 1), out + err)
        after = lab.settings()

        def strip(settings):
            rest = json.loads(json.dumps(settings))
            rest.pop('agent', None)
            rest['hooks']['SubagentStop'] = [e for e in rest['hooks']['SubagentStop'] if e not in stop_entries(settings)]
            return rest
        self.assertEqual(strip(after), strip(before))
        self.assertEqual((after['agent'], len(stop_entries(after))), ('onecrew-lead', 1))
        self.assertNotIn('agent', before)

    def test_apply_is_all_or_nothing_when_a_write_fails(self):
        from unittest import mock
        from onecrew.ledger import Ledger
        from onecrew.v2 import engine_role
        lab = self.lab()
        exclude = lab.root / '.git' / 'info' / 'exclude'
        exclude_before = exclude.read_bytes() if exclude.exists() else None
        real, calls = os.replace, []
        where = str(lab.root)

        def failing(first_bad, always=False):
            def replace(src, dst):
                if not str(src).startswith(where): return real(src, dst)
                calls.append((Path(src).name, Path(dst).name))
                if len(calls) == first_bad or (always and len(calls) > first_bad): raise OSError('disk full')
                return real(src, dst)
            return replace
        everything = lambda: sorted(p.relative_to(lab.root).as_posix() for p in lab.root.rglob('*') if p.is_file() and not p.relative_to(lab.root).as_posix().startswith(('.git/', '.onecrew/')))
        before_tree = everything()
        with mock.patch.object(os, 'replace', failing(2)), self.assertRaises(OSError):
            engine_role.apply(Ledger(lab.root, lab.state), 'P1')
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(everything(), before_tree)                           # no target, no temporary file, no backup left
        self.assertFalse((lab.root / '.claude').exists())
        self.assertEqual(exclude.read_bytes() if exclude.exists() else None, exclude_before)
        self.assertEqual(lab.run('engine-role', 'apply', 'P1')[0], 0)         # and a later run is whole
        rubbish = {'viet.md': lead_role.mark_line('P1') + '\nrac\n', 'soat.md': lead_role.mark_line('P1') + '\nrac2\n'}
        for name, text in rubbish.items(): (lab.root / AGENTS / name).write_text(text, encoding='utf-8', newline='')
        before_tree = everything()
        for bad in range(1, 5):                                               # a failure at any replace puts every old file back
            calls.clear()
            with mock.patch.object(os, 'replace', failing(bad)), self.assertRaises(OSError):
                engine_role.apply(Ledger(lab.root, lab.state), 'P1')
            self.assertEqual(everything(), before_tree, bad)
            self.assertEqual({n: lab.text(n) for n in rubbish}, rubbish, bad)
        calls.clear()                                                         # a failure while putting back is told, not swallowed
        with mock.patch.object(os, 'replace', failing(2, always=True)), self.assertRaises(LedgerError) as caught:
            engine_role.apply(Ledger(lab.root, lab.state), 'P1')
        self.assertIn('could not put back', str(caught.exception))
        self.assertIn('.old', str(caught.exception))
        self.assertEqual(lab.run('engine-role', 'apply', 'P1')[0], 0)

    def test_doctor_names_lead_agent_once(self):
        _, out, _ = self.lab().run('doctor')
        lines = [x for x in out.splitlines() if '[lead-agent]' in x]
        self.assertEqual((len(lines), lines[0].count('[lead-agent]')), (1, 1))

    def test_subagent_stop_covers_the_built_in_roles_and_passes_everything_else(self):
        lab = self.lab()
        self.assertEqual([lab.stop('b1', 'general-purpose', 'x')[0], lab.stop('b2', 'Explore', 'x')[0]], [2, 2])
        quiet = self.lab()
        results = [quiet.stop('a1', 'Plan', 'x')[0], quiet.stop('a1', 'viet', 'Kết quả: ok')[0], quiet.stop(None, 'viet', 'x')[0], quiet.stop('a1', None, 'x')[0],
                   quiet.stop('a1', 'viet', 'x', event='SubagentStart')[0], quiet.stop('a1', 'viet', 'x', event='Stop')[0],
                   quiet.run('hook', 'background', stdin=b'{not json')[0], quiet.run('hook', 'background', stdin=b'')[0]]
        self.assertEqual(results, [0] * 8)
        self.assertEqual(quiet.stop_rows(), [])
        nolead = self.lab(lead='none')
        self.assertEqual(nolead.stop('a1', 'viet', 'x')[0], 0)
        self.assertEqual(nolead.stop_rows(), [])

    def test_plan_lint_warns_for_a_role_without_model_only_with_a_lead(self):
        lab = self.lab(lead='none')
        base = json.loads(json.dumps({'guide': 'g', 'models': [HAIKU, SONNET, OPUS], 'roles': [{'name': 'viet', 'description': 'd', 'tools': ['Read', 'Edit'], 'prompt': 'p'}]}))

        def lint(lead):
            block = dict(base, **({'lead': lead} if lead is not None else {}))
            contract = {'schema_version': 2, 'title': 'Mau', 'size': 'S', 'origin': {'by': 'owner', 'at': '2026-12-21', 'quote': 'mau'},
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
                        'owner_gate': {'acceptance': 'internal', 'amendments': 'record-minor'}, 'profile_version': None, 'assignment': block}
            contract['milestones'].append({'id': 'MR', 'title': 'Soat.', 'max_repairs': 1, 'covers': [], 'verifier': {'type': 'reviewer', 'config': {'provider': 'codex', 'model': 'gpt-6-astra', 'max_minutes': 5, 'criteria': [
                {'id': 'R1', 'question': 'File: a.txt. Judge only lines this diff adds or changes. Is the line plain text? Cite file:line. Fail if not.'}]}}})
            file = lab.base / 'mau.json'
            file.write_text(json.dumps(contract, ensure_ascii=False), encoding='utf-8')
            rc, out, err = lab.run('plan', 'lint', '--file', str(file), '--author', OPUS)
            return rc, out + err

        rc, text = lint({'model': OPUS})
        self.assertEqual(rc, 0, text)
        self.assertIn('[role_model_missing]', text)
        rc, text = lint(None)
        self.assertEqual(rc, 0, text)
        self.assertNotIn('[role_model_missing]', text)
        rc, text = lint({'model': OPUS, 'x': 1})
        self.assertNotEqual(rc, 0)
        self.assertIn('assignment.lead', text)


if __name__ == '__main__':
    unittest.main()
