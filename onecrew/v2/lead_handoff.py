"""CHIPHI45 (I4, I5): the handoff file a NEW lead reads, built from the ledger and git, not from the old lead's memory.

`make` writes one file (<project>/.onecrew/handoff/<plan>.json by default) holding what the plan says now (goal, milestones, open questions, what is left),
the commit and branch, and the one next step the old lead names, locked by a digest. `show` reads it back and says KHONG <code> when it can no longer be
trusted: the file was edited by hand (digest), the commit moved (commit), the tree is dirty (dirty), the contract changed revision (plan). It never
writes. The handoff is DATA: it grants nothing.

`digest_of` and `judge` are pure; the readers of git and of the ledger are below them.
"""
import datetime as dt
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from ..ledger import LedgerError

KEYS = {'v', 'plan', 'revision', 'plan_sha', 'commit', 'branch', 'facts', 'next', 'made', 'digest'}
NEXT_MAX = 300
FOLDER = ('.onecrew', 'handoff')


def digest_of(rec):
    body = {k: v for k, v in rec.items() if k != 'digest'}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def _shape(rec):
    if not isinstance(rec, dict) or set(rec) != KEYS or rec.get('v') != 1: return False
    if not all(isinstance(rec.get(k), str) for k in ('plan', 'plan_sha', 'commit', 'branch', 'made', 'digest')): return False
    if type(rec.get('revision')) is not int or not isinstance(rec.get('facts'), dict) or not isinstance(rec.get('next'), str): return False
    return 1 <= len(rec['next'].strip()) <= NEXT_MAX


def judge(rec, head, dirty, ledger_rev):
    """'ok' or the first code that fails: shape, digest, commit, dirty, plan."""
    if not _shape(rec): return 'shape'
    if rec['digest'] != digest_of(rec): return 'digest'
    if rec['commit'] != head: return 'commit'
    if dirty: return 'dirty'
    if ledger_rev is None: return 'plan'
    if ledger_rev.get('revision') != rec['revision'] or ledger_rev.get('latest_revision') != rec['facts'].get('latest_revision'): return 'plan'
    return 'ok'


# ---- git (read only) ----------------------------------------------------------------------------------------------------

def _git(project, *args):
    exe = shutil.which('git')
    if not exe: raise LedgerError('git was not found.')
    done = subprocess.run([exe, '-C', str(project), *args], capture_output=True, timeout=60)
    if done.returncode != 0: raise LedgerError('git ' + ' '.join(args[:2]) + ' failed: ' + done.stderr.decode('utf-8', 'replace').strip()[:200])
    return done.stdout.decode('utf-8', 'replace')


def head_of(project):
    return _git(project, 'rev-parse', 'HEAD').strip()


def branch_of(project):
    return _git(project, 'rev-parse', '--abbrev-ref', 'HEAD').strip()


def dirty_of(project):
    """The paths git calls changed or untracked, without anything under .onecrew/."""
    parts = _git(project, 'status', '--porcelain', '-z', '--untracked-files=all').split('\0')
    paths, i = [], 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4: continue
        if entry[0] in 'RC' or entry[1] in 'RC': i += 1          # a rename or copy is followed by its old path
        path = entry[3:]
        if entry[:2] == '??' and path.replace('\\', '/').startswith('.onecrew/'): continue        # only what git does not track (an ignored file is not listed at all)
        paths.append(path)
    return paths


# ---- the ledger (read only) ---------------------------------------------------------------------------------------------

def plan_facts(ledger, name):
    """The facts of a plan as `plan show` reads them (raises LedgerError when there is no such plan)."""
    from . import outcome, report
    task, _ = outcome._anchor_events(ledger, name)
    return report._lookup(ledger.state_root, task['request_key'], project_id=ledger.project_id)


def ledger_rev(ledger, name):
    """{'revision', 'latest_revision'} of the plan now, or None when the ledger does not know it."""
    try:
        facts = plan_facts(ledger, name)
        return {'revision': facts['revision'], 'latest_revision': facts['state']['latest']}
    except Exception:                                   # noqa: BLE001 - an unreadable ledger is "the plan does not match"
        return None


def build(ledger, project, name, next_step):
    """The record to write. Raises LedgerError for a wrong next step, an unknown plan or a git failure; the dirty tree is the caller's to judge."""
    from . import resume_pack
    text = next_step.strip() if isinstance(next_step, str) else ''
    if not 1 <= len(text) <= NEXT_MAX: raise LedgerError(f'--next: 1 to {NEXT_MAX} characters.')
    pack = resume_pack.build(ledger, name)
    facts = plan_facts(ledger, name)
    sha = ''
    try:
        sha = str(facts['state']['revisions'][facts['revision']].get('sha') or '')
    except (KeyError, TypeError, AttributeError):
        pass
    req = pack.get('requirement') or {}
    rec = {'v': 1, 'plan': name, 'revision': pack['revision'], 'plan_sha': sha, 'commit': head_of(project), 'branch': branch_of(project),
           'facts': {'latest_revision': pack['latest_revision'], 'status': pack['status'], 'title': req.get('title'), 'goal': req.get('goal'),
                     'milestones': [{'id': m['id'], 'title': m['title'], 'state': m['state'], 'why': m['why']} for m in pack['milestones']],
                     'open_questions': [{'request': q['request'], 'question': q['question']} for q in pack['open_questions']],
                     'remaining': pack['remaining']},
           'next': text, 'made': dt.datetime.now(dt.timezone.utc).isoformat()}
    rec['digest'] = digest_of(rec)
    return rec


def default_path(project, name):
    return Path(project).joinpath(*FOLDER, name + '.json')


def render(rec):
    """The handoff as text for the new lead (the stored sentences are data)."""
    facts = rec['facts']
    remaining = facts.get('remaining') or {}
    lines = [f'Kế hoạch {rec["plan"]} · bản {rec["revision"]}/{facts.get("latest_revision")} · nhánh {rec["branch"]}',
             f'Mục tiêu: «{facts.get("goal")}»', 'Mốc:']
    lines += [f'  {m.get("id")} {m.get("state")} · {m.get("why")} · «{m.get("title")}»' for m in facts.get('milestones') or []] or ['  không có mốc']
    lines.append('Câu hỏi còn mở:')
    lines += [f'  {q.get("request")} «{q.get("question")}»' for q in facts.get('open_questions') or []] or ['  không có']
    who = remaining.get('who')
    lines.append('Việc còn lại: ' + (str(remaining.get('what')) if who is None else f'{who} — {remaining.get("what")}'))
    lines.append(f'Bước kế: {rec["next"].strip()}')
    return '\n'.join(lines)
