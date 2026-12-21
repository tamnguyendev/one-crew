"""LEADDIEUPHOI: the review result frame. `review template` prints it from the running contract; `review check` judges a result file (one line, writes nothing)."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

KEYS = {'v', 'turn', 'commit', 'ok', 'criteria', 'findings'}
FINDING = {'file', 'line', 'level', 'file_sha', 'line_sha'}


def _h(data):
    return hashlib.sha256(data).hexdigest()


def _shape(r):
    if not isinstance(r, dict) or set(r) != KEYS or type(r['v']) is not int or r['v'] != 1 or type(r['ok']) is not bool:
        return False
    if not all(isinstance(r[k], str) for k in ('turn', 'commit')) or not isinstance(r['criteria'], list) or not isinstance(r['findings'], list):
        return False
    if not all(isinstance(c, dict) and set(c) == {'id', 'pass'} and isinstance(c['id'], str) and type(c['pass']) is bool for c in r['criteria']):
        return False
    return all(isinstance(f, dict) and set(f) == FINDING and isinstance(f['file'], str) and type(f['line']) is int and f['line'] >= 1
               and f['level'] in ('block', 'note') and isinstance(f['file_sha'], str) and isinstance(f['line_sha'], str) for f in r['findings'])


def judge(result, commit, files, turn, tep=None, raw_sha=None):
    """shape, turn, commit, tep, file_sha, line, contradiction, findings, ok (first that applies)."""
    if not _shape(result):
        return 'shape'
    if result['turn'] != turn:
        return 'turn'
    if result['commit'] != commit:
        return 'commit'
    if tep is not None and tep != raw_sha:
        return 'tep'
    for f in result['findings']:
        data = files.get(f['file'])
        if data is None or _h(data) != f['file_sha']:
            return 'file_sha'
        lines = data.decode('utf-8', 'replace').splitlines()
        if f['line'] > len(lines) or _h(lines[f['line'] - 1].encode('utf-8')) != f['line_sha']:
            return 'line'
    blocks = any(f['level'] == 'block' for f in result['findings'])
    passed = all(c['pass'] for c in result['criteria'])
    if result['ok'] != (passed and not blocks):
        return 'contradiction'
    return 'ok' if result['ok'] else 'findings'


def _git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], capture_output=True)


def _template(a):
    from ..ledger import Ledger
    from . import contract as contracts, plan as plans
    from . import where
    project = Path(a.project) if a.project else Path.cwd()
    state_root = where.state_root_for(project, Path(a.state_root) if a.state_root else None)
    if state_root is None:                      # no flag, no config.json: the state root the project's running contract names
        try:
            named = json.loads((project / '.onecrew' / 'active-plan.json').read_text(encoding='utf-8-sig')).get('state_root')
            state_root = Path(named) if isinstance(named, str) and named else None
        except Exception:
            state_root = None
    ledger = Ledger(project, state_root)
    with ledger.transaction() as conn:
        st = plans.derive(ledger, conn, a.plan)
    rev = st['latest']
    con = contracts.read_revision(ledger, st['selector'], rev, st['revisions'][rev]['sha'])[0]
    m = next((x for x in con['milestones'] if x['id'] == a.milestone and x['verifier']['type'] == 'reviewer'), None)
    if not m:
        print('khong co moc soat nay')
        return 2
    print(json.dumps({'v': 1, 'turn': a.turn, 'milestone': a.milestone, 'criteria': [{'id': q['id'], 'question': q['question']} for q in m['verifier']['config']['criteria']],
                      'scope': con['scope']['owned'], 'result_path': f'.onecrew/scratch/soat-{a.turn}.json', 'fields': sorted(KEYS),
                      'note': 'file_sha = sha256 of the bytes of `git show <commit>:<file>`; line_sha = sha256 of that line after removing its line break (LF or CRLF); line counts from 1. commit = the reviewed commit, usually HEAD.'},
                     ensure_ascii=False))
    return 0


def _check(a):
    # --commit is the commit under review (default HEAD). A result whose own `commit` differs is a stale head: judge() answers 'commit'.
    # We do not force HEAD when the caller names a commit.
    commit = _git(a.repo, 'rev-parse', a.commit).stdout.decode().strip()
    codes = []
    teps = a.tep or []
    if len(teps) > 1 and len(teps) != len(a.file):          # one --tep per --file; a single --tep belongs to the one file whose bytes it names
        print('KHONG dung so --tep phai bang so --file')
        return 2
    if len(teps) == 1 and len(a.file) > 1:
        shas = [_h(Path(n).read_bytes()) if Path(n).is_file() else None for n in a.file]
        if teps[0] not in shas:                      # a single --tep that names none of the files is a wrong tep, not the first file's
            print('KHONG tep')
            return 1
        teps = [teps[0] if sha == teps[0] else None for sha in shas]
    for name in a.file:
        path = Path(name)
        if not path.is_file():
            print('KHONG thieu tep')
            return 2
        raw = path.read_bytes()
        try:
            res = json.loads(raw)
        except Exception:
            res = None
        files = {}
        if isinstance(res, dict) and isinstance(res.get('findings'), list):
            for f in res['findings']:
                if isinstance(f, dict) and isinstance(f.get('file'), str):
                    got = _git(a.repo, 'show', f'{commit}:{f["file"]}')
                    if got.returncode == 0:
                        files[f['file']] = got.stdout
        codes.append(judge(res, commit, files, a.turn, (teps[len(codes)] if teps else None), _h(raw)))
    if len(set(codes)) > 1:
        print('KHONG conflict hai tep soat mau thuan: goi soat moi bang onecrew review template')
        return 1
    print('DAT ok' if codes[0] == 'ok' else 'KHONG ' + codes[0])
    return 0 if codes[0] == 'ok' else 1


def main(argv):
    p = argparse.ArgumentParser(prog='onecrew review')
    p.add_argument('--project')
    p.add_argument('--state-root')
    verbs = p.add_subparsers(dest='group').add_parser('review').add_subparsers(dest='verb')
    t = verbs.add_parser('template')
    t.add_argument('plan')
    t.add_argument('--milestone', required=True)
    t.add_argument('--turn', required=True)
    c = verbs.add_parser('check')
    c.add_argument('--file', action='append', required=True)
    c.add_argument('--repo', required=True)
    c.add_argument('--commit', default='HEAD', help='the commit under review, usually HEAD (default)')
    c.add_argument('--turn', required=True)
    c.add_argument('--tep', action='append')
    a = p.parse_args(argv)
    try:
        return _template(a) if a.verb == 'template' else _check(a)
    except SystemExit:
        raise
    except Exception as exc:
        print(f'KHONG loi {type(exc).__name__}')
        return 2
