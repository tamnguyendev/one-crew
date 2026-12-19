# -*- coding: utf-8 -*-
"""Kiem KHAIBAN: khoi release trong hop dong, `release check`, loi nhac lint, co van, tro giup CLI."""
import copy
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

QUESTIONS_SHA = '320b551c2bbaefed93b6b11cf05e51f3eec3719a507caa7696466e1fbe82bf1c'
CLI = ('import sys; sys.path.insert(0, sys.argv[1]); sys.argv=["onecrew"]+sys.argv[2:]; '
       'from onecrew.cli import main; raise SystemExit(main())')
VERSION = '2.5.0.dev44'
NOW = '2026-12-17T00:00:00+00:00'
A40, B40, C40, D40 = 'a' * 40, 'b' * 40, 'c' * 40, 'd' * 40
LEDGER_FILE = 'ledger.' + 'sq' + 'lite3'

BASE = {
    "schema_version": 2, "title": "THU: sua tai lieu nho", "size": "S",
    "origin": {"by": "owner", "at": "2026-12-17", "quote": "thu khai ban"},
    "understanding": {"restated_goal": "Sua mot dong trong tai lieu.",
                      "target": {"repo": ".", "ref": "HEAD", "paths": ["docs/a.md"]},
                      "assumptions": [{"evidence": "docs/a.md:1", "text": "Tep co mot dong."}], "confidence": "high",
                      "unknowns": [], "no_unknowns_because": "Viec nho, mot tep, da doc tep."},
    "preconditions": [{"id": "P1", "check": "ref_resolves", "args": {"repo": ".", "ref": "HEAD"}, "why": "Repo co commit."}],
    "output": ["Tep docs/a.md co them mot dong.", "Ban xem tep."],
    "scope": {"owned": ["docs/a.md"]}, "non_goals": ["Khong sua ma"],
    "items": [{"id": "I1", "milestone": "M1", "source": "origin", "tier": "must", "title": "Them mot dong vao tep"},
              {"id": "I2", "milestone": "M2", "source": "origin", "tier": "must", "title": "Ban xem tep"}],
    "decisions": [],
    "milestones": [{"id": "M1", "title": "Tai lieu doc duoc", "mode": "once", "max_repairs": 2, "covers": ["O1"],
                    "verifier": {"type": "doc", "config": {"docs": ["docs/a.md"]}}},
                   {"id": "M2", "title": "Ban xem tep", "mode": "once", "max_repairs": 1, "covers": ["O2"],
                    "verifier": {"type": "owner-manual", "config": {}}}],
    "budget": {"max_calls": 120, "time": 240}, "attention": {"questions": 1},
    "stop": {"max_repairs_total": 3, "max_stuck": 2},
    "presentation": {"request": "Thu khai ban phat hanh.", "user_sees": ["Tep co them mot dong."],
                     "acceptance_steps": ["Ban co thay dong moi khong?"], "not_doing": "Khong doi ma.",
                     "guard": "May kiem doc tep.", "risk": ["Rui ro nho."]},
    "authority": {"apply_to_project": False, "auto_accept": [], "branch_at": "pinned_head", "commands": False,
                  "edit": True, "edit_tests": False, "granted_actions": [], "local_branches": [], "self_decide": [],
                  "unconfined_commands": False},
    "owner_gate": {"acceptance": "visible", "amendments": "approve-all"}, "profile_version": None,
    "assignment": {"guide": "# Huong dan\n\nGoi vai sua.\n",
                   "roles": [{"name": "sua", "description": "Them mot dong.", "tools": ["Read", "Edit"],
                              "model": "claude-sonnet-5-5", "prompt": "Them mot dong."}],
                   "models": ["claude-sonnet-5-5"], "max_usd": 1, "max_tokens": 100000},
}
TRIAL_MILESTONE = {"id": "M3", "title": "Thu nhu nguoi dung tren goi", "mode": "once", "max_repairs": 1, "covers": ["O1"],
                   "verifier": {"type": "command", "config": {"argv": ["onecrew", "release", "trial", "REL-T"], "cwd": None,
                                                              "inputs": ["docs"], "env_inputs": [str(Path(__file__).resolve())],
                                                              "max_minutes": 60}}}


def release_block(**over):
    r = {"version": VERSION, "previous_tag": "v2.5.0.dev43",
         "works": [{"plan": "W1", "commit": A40, "tree": B40, "need": "accepted", "trials": ["HOP-MOT-LAN-BAM", "PLAN-THU-HAI"]},
                   {"plan": "W2", "commit": C40, "tree": D40, "need": "passed", "milestones": ["M1"],
                    "no_trial_because": "Chi doi chu trong tai lieu."}],
         "trial_milestone": "M3",
         "known_limits": [{"trial": "MOI-TRUONG-KHAC", "text": "Khoi tao duoi thu muc may khac: chay lai init."}]}
    r.update(over)
    return r


def contract(release=None, trial=True, owned=None, title=None):
    c = copy.deepcopy(BASE)
    if trial:
        c['milestones'].append(copy.deepcopy(TRIAL_MILESTONE))
    if owned:
        c['scope']['owned'] = owned
        c['understanding']['target']['paths'] = owned
    if title:
        c['title'] = title
    if release is not None:
        c['release'] = release
    return c


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='khaiban-')).resolve()
        self.addCleanup(self._rm)
        for d in ('home', 'la', 'ap', 'cfg'):
            (self.tmp / d).mkdir()
        self.env = dict(os.environ)
        self.env.update(HOME=str(self.tmp / 'home'), USERPROFILE=str(self.tmp / 'home'), LOCALAPPDATA=str(self.tmp / 'la'),
                        APPDATA=str(self.tmp / 'ap'), CLAUDE_CONFIG_DIR=str(self.tmp / 'cfg'),
                        PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
        p = mock.patch.dict(os.environ, {k: self.env[k] for k in ('HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'CLAUDE_CONFIG_DIR')})
        p.start()
        self.addCleanup(p.stop)

    def _rm(self):
        def onerr(f, path, exc):
            try:
                os.chmod(path, 0o700)
                f(path)
            except Exception:
                pass
        shutil.rmtree(self.tmp, onerror=onerr)

    def run_cmd(self, cmd, cwd=None, timeout=150):
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=self.env, cwd=str(cwd or self.tmp), timeout=timeout)
        return r.returncode, r.stdout, r.stderr

    def oc(self, *args, cwd=None):
        return self.run_cmd([sys.executable, '-I', '-B', '-X', 'utf8', '-c', CLI, str(ROOT), *args], cwd=cwd)

    def git(self, repo, *a):
        r = subprocess.run(['git', '-C', str(repo), '-c', 'user.name=k', '-c', 'user.email=k@k', *a], capture_output=True,
                           text=True, encoding='utf-8', errors='replace', env=self.env)
        return r.stdout.strip()

    def new_repo(self, name='repo'):
        r = self.tmp / name
        (r / 'docs').mkdir(parents=True)
        (r / 'docs' / 'a.md').write_text('# A\n', encoding='utf-8')
        (r / 'docs' / 'CHANGELOG.md').write_text('# Nhat ky\n', encoding='utf-8')
        (r / 'pyproject.toml').write_text('[project]\nname = "x"\n', encoding='utf-8')
        self.git(r, 'init', '-q', '-b', 'main')
        self.git(r, 'add', '.')
        self.git(r, 'commit', '-qm', 'goc')
        return r

    def commit_file(self, repo, name):
        (repo / 'docs' / name).write_text(name + '\n', encoding='utf-8')
        self.git(repo, 'add', '.')
        self.git(repo, 'commit', '-qm', name)
        return self.git(repo, 'rev-parse', 'HEAD'), self.git(repo, 'rev-parse', 'HEAD^{tree}')

    def write_json(self, name, raw):
        f = self.tmp / f'{name}-{uuid.uuid4().hex[:6]}.json'
        f.write_text(json.dumps(raw, ensure_ascii=False), encoding='utf-8')
        return f


class Ledger:
    """So tam: propose bang CLI that, roi chen su kien du truong nhu k3 cua bo kiem M1."""

    def __init__(self, t, repo):
        self.t, self.repo, self.state = t, repo, t.tmp / 'so'
        self.state.mkdir(exist_ok=True)

    def args(self, project=None):
        return ['--project', project or self.repo, '--state-root', self.state]

    def propose(self, name, raw, project=None):
        f = self.t.write_json(name, raw)
        c, o, e = self.t.oc(*self.args(project), 'plan', 'propose', name, '--file', f, '--author', 'claude-opus-5-5',
                            cwd=project or self.repo)
        self.t.assertEqual(c, 0, (o + e)[-400:])

    def amend(self, name, raw):
        f = self.t.write_json(name, raw)
        c, o, e = self.t.oc(*self.args(), 'plan', 'amend', name, '--file', f, '--reason', 'ban 2', '--author', 'claude-opus-5-5',
                            cwd=self.repo)
        self.t.assertEqual(c, 0, (o + e)[-400:])

    def _con(self):
        return sqlite3.connect(str(self.state / LEDGER_FILE))

    def task_of(self, name):
        con = self._con()
        try:
            for tid, payload in con.execute("SELECT task_id, payload FROM events WHERE kind='plan.proposed' ORDER BY seq"):
                if json.loads(payload).get('plan') == name:
                    return tid
        finally:
            con.close()
        raise RuntimeError(name)

    def rev_sha(self, name, revision):
        con = self._con()
        try:
            for (payload,) in con.execute("SELECT payload FROM events WHERE task_id=? AND kind IN ('plan.proposed','plan.amended') ORDER BY seq",
                                          (self.task_of(name),)):
                body = json.loads(payload)
                if body.get('revision') == revision:
                    return body['sha']
        finally:
            con.close()
        raise RuntimeError(f'{name} rev {revision}')

    def add(self, name, kind, payload):
        con = self._con()
        try:
            body = dict({'at': NOW}, **payload, plan=name)
            con.execute('INSERT INTO events(task_id,kind,payload,created_at) VALUES(?,?,?,?)',
                        (self.task_of(name), kind, json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(',', ':')), NOW))
            con.commit()
        finally:
            con.close()

    def approve(self, name, revision=1):
        self.add(name, 'plan.approved', {'revision': revision, 'sha': self.rev_sha(name, revision), 'by': 'owner',
                                         'reference': 'test: duyet gia', 'ticked': [], 'chosen': None, 'base_artifact': None,
                                         'actor_env': None, 'ai_session': 'unknown'})

    def accept(self, name, tree, revision=1):
        self.add(name, 'plan.accepted', {'revision': revision, 'sha': self.rev_sha(name, revision), 'by': 'owner',
                                         'reference': 'test: nghiem thu gia', 'artifact_sha': tree, 'receipts': {},
                                         'actor_env': None, 'ai_session': 'unknown'})

    def passed(self, name, milestone, tree, revision=1):
        self.add(name, 'milestone.passed', {'revision': revision, 'milestone': milestone,
                                            'plan_sha': self.rev_sha(name, revision), 'artifact_sha': tree})

    def check(self, name='REL-T', ref='HEAD', project=None, js=True):
        a = ['release', 'check', name, '--ref', ref] + (['--json'] if js else [])
        c, o, e = self.t.oc(*self.args(project), *a, cwd=project or self.repo)
        out = None
        if js:
            try:
                out = json.loads(o.strip().splitlines()[-1])
            except (ValueError, IndexError):
                out = None
        return c, out, o + e

    def snapshot(self):
        out = {}
        for top in (self.state, self.t.tmp / 'repo', self.t.tmp / 'repo2'):
            if top.is_dir():
                for x in sorted(top.rglob('*')):
                    if x.is_file() and not x.name.endswith('.lock'):
                        out[str(x)] = hashlib.sha256(x.read_bytes()).hexdigest()
        return out


def work(js, name):
    return next((w for w in (js or {}).get('works', []) if w.get('plan') == name), {})


class ReleaseCheckTests(Base):
    def fixture(self, rel_name='REL-T'):
        self.repo = self.new_repo()
        self.cw1, self.tw1 = self.commit_file(self.repo, 'w1.md')
        self.cw2, self.tw2 = self.commit_file(self.repo, 'w2.md')
        self.L = Ledger(self, self.repo)
        works = [{"plan": "W1", "commit": self.cw1, "tree": self.tw1, "need": "accepted", "trials": ["HOP-MOT-LAN-BAM"]},
                 {"plan": "W2", "commit": self.cw2, "tree": self.tw2, "need": "passed", "milestones": ["M1"],
                  "no_trial_because": "Chi tai lieu."}]
        self.works = works
        self.L.propose('W1', contract())
        self.L.propose('W2', contract())
        self.L.propose(rel_name, contract(release_block(works=works)))
        return self.L

    def ready(self):
        L = self.fixture()
        L.approve('REL-T')
        L.approve('W1')
        L.accept('W1', self.tw1)
        L.approve('W2')
        L.passed('W2', 'M1', self.tw2)
        return L

    def test_release_check_pass(self):
        L = self.ready()
        c, js, txt = L.check()
        self.assertEqual(c, 0, txt)
        self.assertTrue(js and js.get('ok') is True, txt)
        self.assertEqual((js['plan'], js['revision'], js['version']), ('REL-T', 1, VERSION))
        self.assertIn('ref', js)
        self.assertTrue(work(js, 'W1').get('ok') and work(js, 'W2').get('ok'), txt)

    def test_release_check_unapproved_plan_fails(self):
        L = self.fixture()
        c, js, txt = L.check()
        self.assertNotEqual(c, 0, txt)

    def test_release_check_accepted_tree_mismatch(self):
        L = self.ready()
        L.accept('W1', 'e' * 40)
        c, js, txt = L.check()
        self.assertNotEqual(c, 0, txt)
        self.assertIs(js and js.get('ok'), False)
        self.assertIs(work(js, 'W1').get('ok'), False)
        self.assertTrue(str(work(js, 'W1').get('why') or '').strip())
        self.assertIs(work(js, 'W2').get('ok'), True)

    def test_release_check_commit_not_ancestor_of_ref(self):
        L = self.ready()
        self.git(self.repo, 'checkout', '-q', '-b', 'lac', 'HEAD~2')
        self.commit_file(self.repo, 'x.md')
        self.git(self.repo, 'checkout', '-q', 'main')
        c, js, txt = L.check(ref='lac')
        self.assertNotEqual(c, 0, txt)
        self.assertIs(work(js, 'W1').get('ok'), False, txt)
        self.assertTrue(str(work(js, 'W1').get('why') or '').strip())

    def test_release_check_unapproved_amendment_ignored(self):
        L = self.ready()
        L.amend('REL-T', contract(release_block(works=[self.works[1]])))
        c, js, txt = L.check()
        self.assertEqual(js and js.get('revision'), 1, txt)
        self.assertEqual(c, 0, txt)
        self.assertIn('W1', [w.get('plan') for w in js['works']])

    def test_release_check_ambiguous_name_then_project_declared(self):
        L = self.ready()
        repo2 = self.new_repo('repo2')
        L.propose('W1', contract(), project=repo2)
        c, js, txt = L.check()
        self.assertNotEqual(c, 0, txt)
        self.assertIs(work(js, 'W1').get('ok'), False, txt)
        self.assertTrue(re.search('mơ hồ|ambiguous', txt, re.I), txt)
        works = copy.deepcopy(self.works)
        works[0]['project'] = str(self.repo)
        L.propose('REL-T2', contract(release_block(works=works)))
        L.approve('REL-T2')
        c, js, txt = L.check('REL-T2')
        self.assertEqual(c, 0, txt)
        self.assertTrue(js and js.get('ok') is True, txt)

    def test_release_check_read_only(self):
        L = self.ready()
        before = L.snapshot()
        c, js, txt = L.check()
        L.check(ref='HEAD', js=False)
        self.assertEqual(c, 0, txt)
        self.assertEqual(before, L.snapshot())

    def test_release_check_text_form(self):
        L = self.ready()
        c, o, e = self.oc(*L.args(), 'release', 'check', 'REL-T', '--ref', 'HEAD', cwd=self.repo)
        self.assertEqual(c, 0, o + e)
        self.assertTrue(all(n in o for n in ('W1', 'W2')), o + e)
        self.assertIn(VERSION, o)
        self.assertFalse(re.search(r'[0-9a-f]{40}', o), o)


class ValidateTests(Base):
    def v(self, raw):
        from onecrew.v2 import contract as C
        return C.validate(raw)

    def bad(self, raw, field):
        from onecrew.ledger import LedgerError
        with self.assertRaises(LedgerError) as cm:
            self.v(raw)
        msg = str(cm.exception)
        self.assertIn('release', msg)
        self.assertIn(field, msg)

    def w(self, **k):
        return release_block(works=[dict(release_block()['works'][0], **k)])

    def test_validate_release_block_accepted(self):
        for name, rel in (('40', release_block()),
                          ('64', self.w(commit='e' * 64, tree='f' * 64))):
            out = self.v(contract(rel))
            self.assertIn('release', out, name)
            self.assertEqual(out['release']['works'][0]['plan'], 'W1')

    def test_validate_without_release_block_unchanged(self):
        a, b = self.v(contract(None)), self.v(contract(None))
        self.assertNotIn('release', a)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_validate_release_rejects_bad_fields(self):
        self.bad(contract(self.w(tree='abc')), 'tree')
        self.bad(contract(self.w(need='done')), 'need')
        self.bad(contract(release_block(works=[{"plan": "W2", "commit": C40, "tree": D40, "need": "passed"}])), 'milestones')
        self.bad(contract(self.w(need='accepted', milestones=['M1'])), 'milestones')
        self.bad(contract(release_block(trial_milestone='M9')), 'trial_milestone')
        self.bad(contract(self.w(trials=['hop mot lan'])), 'trials')
        self.bad(contract(self.w(extra=1)), 'extra')
        self.bad(contract(release_block(works=[])), 'works')
        self.bad(contract(release_block(works=[dict(release_block()['works'][0], plan=f'W{i}') for i in range(21)])), 'works')
        self.bad(contract(self.w(plan='')), 'plan')

    def test_validate_release_duplicate_plan_rules(self):
        w0 = release_block()['works'][0]
        self.bad(contract(release_block(works=[w0, dict(w0)])), 'plan')
        base = Path(tempfile.gettempdir()).resolve()
        ok = release_block(works=[dict(w0, project=str(base / 'wt1')), dict(w0, project=str(base / 'wt2'))])
        self.assertIn('release', self.v(contract(ok)))


class LintTests(Base):
    def lint(self, raw, repo=None):
        repo = repo or self.tmp / 'repo'
        if not repo.is_dir():
            repo = self.new_repo()
        f = self.write_json('lint', raw)
        state = self.tmp / 'so'
        state.mkdir(exist_ok=True)
        c, o, e = self.oc('--project', repo, '--state-root', state, 'plan', 'lint', '--file', f, '--author', 'claude-opus-5-5', cwd=repo)
        return c, o + e

    def codes(self, text):
        return {k for k in ('release_trial_missing', 'release_work_no_trial', 'release_block_missing') if f'[{k}]' in text}

    def test_lint_release_warnings_cli(self):
        no_trial_ms = {k: v for k, v in release_block().items() if k != 'trial_milestone'}
        ws = release_block(works=[{"plan": "W3", "commit": A40, "tree": B40, "need": "accepted"}])
        cases = [
            (contract(release_block()), set()),
            (contract(no_trial_ms), {'release_trial_missing'}),
            (contract(release_block(trial_milestone='M2')), {'release_trial_missing'}),
            (contract(ws), {'release_work_no_trial'}),
            (contract(None, trial=False, title='REL44: phat hanh thu'), {'release_block_missing'}),
        ]
        for raw, want in cases:
            c, txt = self.lint(raw)
            self.assertEqual(self.codes(txt), want, txt)
            self.assertEqual(c, 0, txt)

    def test_lint_ordinary_contract_no_release_warning(self):
        owned = ['pyproject.toml', 'docs/CHANGELOG.md', 'docs/a.md']
        for raw in (contract(None, trial=False), contract(None, trial=False, owned=owned)):
            c, txt = self.lint(raw)
            self.assertEqual(self.codes(txt), set(), txt)
            self.assertEqual(c, 0, txt)

    def test_lint_release_warnings_function(self):
        from onecrew.v2 import contract as C, lint
        good = lint.release_warnings(C.validate(contract(release_block())))
        self.assertEqual(good, [])
        bad = lint.release_warnings(C.validate(contract({k: v for k, v in release_block().items() if k != 'trial_milestone'})))
        self.assertIn('release_trial_missing', [code for code, _ in bad])
        self.assertTrue(all(isinstance(t, str) and t for _, t in bad))
        plain = lint.release_warnings(C.validate(contract(None, trial=False)))
        self.assertEqual(plain, [])


class AdvisorTests(Base):
    def prompt(self, raw):
        from onecrew.v2 import contract as C
        from onecrew.v2.verifiers import advisor
        return advisor.build_prompt(C.validate(raw), 'R1. test rule', None)

    def test_advisor_prompt_mentions_release_block(self):
        raw = contract({k: v for k, v in release_block().items() if k != 'trial_milestone'})
        p = self.prompt(raw)
        for s in ('"release"', 'W1', 'HOP-MOT-LAN-BAM', 'release_trial_missing'):
            self.assertIn(s, p)

    def test_advisor_prompt_plain_contract_has_no_release(self):
        self.assertNotIn('"release"', self.prompt(contract(None, trial=False)))

    def test_advisor_questions_unchanged(self):
        from onecrew.v2.verifiers import advisor
        sha = hashlib.sha256(json.dumps(advisor.QUESTIONS, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(sha, QUESTIONS_SHA)


class CliHelpTests(Base):
    def test_cli_release_group_and_help(self):
        from onecrew.v2 import cli
        self.assertIn('release', cli.GROUPS)
        self.assertTrue(any(l.startswith('  release ') for l in cli.help_lines().splitlines()))


if __name__ == '__main__':
    unittest.main()
