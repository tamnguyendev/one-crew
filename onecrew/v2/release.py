"""The optional ``release`` block of a v2 contract (KHAIBAN).

A release names the works that ship together: each work's plan, the git commit and tree the owner pinned, and whether that work
must be accepted or have named milestones passed on that tree. ``normalize`` checks the block when a contract is written.

``onecrew release check`` only reads the ledger and git. It never writes a file, never emits an event, and it never gates
approval or acceptance.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from ..ledger import Ledger, LedgerError, text_field
from . import namespaces

MAX_WORKS = 20
MAX_TRIALS = 20
MAX_LIMITS = 20
_RELEASE_KEYS = {'version', 'previous_tag', 'works', 'trial_milestone', 'known_limits'}
_WORK_KEYS = {'plan', 'project', 'commit', 'tree', 'need', 'milestones', 'trials', 'no_trial_because'}
_OBJECT_ID = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
_MILESTONE_ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}')
_TRIAL_CODE = re.compile(r'[A-Z0-9][A-Z0-9-]{0,63}')
_LONG_HASH = re.compile(r'[0-9a-fA-F]{64}|[0-9a-fA-F]{40}')


def _unknown(value, allowed, name):
    if not isinstance(value, dict):
        raise LedgerError(f'{name}: expected an object.')
    extra = sorted(set(value) - set(allowed))
    if extra:
        raise LedgerError(f'{name}: unknown fields {", ".join(extra)}')
    return value


def _object_id(value, name):
    if not isinstance(value, str) or not _OBJECT_ID.fullmatch(value):
        raise LedgerError(f'{name}: expected a lowercase git object id of 40 or 64 hex characters.')
    return value


def _milestone_id(value, name):
    if not isinstance(value, str) or not _MILESTONE_ID.fullmatch(value):
        raise LedgerError(f'{name}: expected a short id like M1.')
    return value


def _trial_code(value, name):
    if not isinstance(value, str) or not _TRIAL_CODE.fullmatch(value):
        raise LedgerError(f'{name}: expected a trial code such as HOP-MOT-LAN-BAM.')
    return value


def _plan_name(value, name):
    """Store the bare plan name: ``plan-ns:W1`` and ``plan:W1`` both become ``W1``."""
    try:
        bare, _anchor = namespaces.parse(value)
    except LedgerError as error:
        raise LedgerError(f'{name}: {error}') from error
    return bare


def _project_fold(path):
    """Same fold Ledger uses for a checkout: normcase of the resolved path."""
    return os.path.normcase(str(Path(path).resolve()))


def _work(value, index):
    name = f'release.works[{index}]'
    value = _unknown(value, _WORK_KEYS, name)
    plan = _plan_name(value.get('plan'), name + '.plan') if 'plan' in value else None
    if plan is None:
        raise LedgerError(f'{name}.plan: expected a plan name.')
    work = {'plan': plan}
    if 'project' in value:
        project = text_field(value['project'], name + '.project', 300)
        if not os.path.isabs(project):
            raise LedgerError(f'{name}.project: expected an absolute path.')
        work['project'] = project
    for key in ('commit', 'tree'):
        if key not in value:
            raise LedgerError(f'{name}.{key}: expected a lowercase git object id of 40 or 64 hex characters.')
        work[key] = _object_id(value[key], f'{name}.{key}')
    if value.get('need') not in ('accepted', 'passed'):
        raise LedgerError(f'{name}.need: accepted or passed.')
    work['need'] = value['need']
    if work['need'] == 'accepted':
        if 'milestones' in value:
            raise LedgerError(f'{name}.milestones: refused when need is accepted.')
    else:
        work['milestones'] = _milestones(value.get('milestones'), name + '.milestones')
    if 'trials' in value:
        work['trials'] = _distinct(_trial_list(value['trials'], name + '.trials'), name + '.trials')
    if 'no_trial_because' in value:
        work['no_trial_because'] = text_field(value['no_trial_because'], name + '.no_trial_because', 500)
    return work


def _milestones(value, name):
    if not isinstance(value, list) or not value:
        raise LedgerError(f'{name}: expected a non-empty list of distinct milestone ids.')
    return _distinct([_milestone_id(item, name) for item in value], name)


def _trial_list(value, name):
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_TRIALS:
        raise LedgerError(f'{name}: expected a list of 1-{MAX_TRIALS} distinct trial codes.')
    return [_trial_code(item, name) for item in value]


def _distinct(items, name):
    seen = set()
    for item in items:
        if item in seen:
            raise LedgerError(f'{name}: {item} is listed twice.')
        seen.add(item)
    return items


def _works(value):
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_WORKS:
        raise LedgerError(f'release.works: expected a list of 1-{MAX_WORKS} entries.')
    works = [_work(item, index) for index, item in enumerate(value)]
    seen = {}
    for index, work in enumerate(works):
        key = (work['plan'], _project_fold(work['project']) if 'project' in work else None)
        if key in seen:
            raise LedgerError(f"release.works[{index}].plan: {work['plan']} is listed twice (same plan and project)")
        seen[key] = index
    return works


def _limits(value):
    if not isinstance(value, list) or len(value) > MAX_LIMITS:
        raise LedgerError(f'release.known_limits: expected a list of 0-{MAX_LIMITS} entries.')
    out = []
    for index, item in enumerate(value):
        name = f'release.known_limits[{index}]'
        item = _unknown(item, {'trial', 'text'}, name)
        if 'trial' not in item:
            raise LedgerError(f'{name}.trial: expected a trial code such as HOP-MOT-LAN-BAM.')
        if 'text' not in item:
            raise LedgerError(f'{name}.text: expected non-empty text, at most 500 characters.')
        out.append({'trial': _trial_code(item['trial'], name + '.trial'), 'text': text_field(item['text'], name + '.text', 500)})
    return out


def normalize(value, milestone_ids):
    """A new release dict with only the keys that were given, or LedgerError. Every error names a ``release...`` path."""
    value = _unknown(value, _RELEASE_KEYS, 'release')
    if 'version' not in value:
        raise LedgerError('release.version: expected non-empty text, at most 40 characters.')
    if 'works' not in value:
        raise LedgerError(f'release.works: expected a list of 1-{MAX_WORKS} entries.')
    out = {'version': text_field(value['version'], 'release.version', 40)}
    if 'previous_tag' in value:
        out['previous_tag'] = text_field(value['previous_tag'], 'release.previous_tag', 80)
    out['works'] = _works(value['works'])
    if 'trial_milestone' in value:
        milestone = _milestone_id(value['trial_milestone'], 'release.trial_milestone')
        if milestone not in milestone_ids:
            raise LedgerError(f'release.trial_milestone: {milestone} is not a milestone of this contract.')
        out['trial_milestone'] = milestone
    if 'known_limits' in value:
        out['known_limits'] = _limits(value['known_limits'])
    return out


def _project_id(path):
    """digest(normcase(resolve(path))), the same id Ledger stores for a project directory."""
    from ..specs import digest
    try:
        folded = _project_fold(path)
    except OSError:
        return None
    return digest(folded)


def _task_rows(conn, plan):
    rows = conn.execute(
        'SELECT id, project_id, project_path, request_key FROM tasks WHERE request_key IN (?, ?)',
        (namespaces.NAMESPACED + plan, namespaces.LEGACY + plan)).fetchall()
    return [{key: row[key] for key in ('id', 'project_id', 'project_path', 'request_key')} for row in rows]


def _prefer_namespaced(rows):
    """One project can hold both anchors; the namespaced root is the one the new layout writes."""
    for row in rows:
        if str(row['request_key']).startswith(namespaces.NAMESPACED):
            return row
    return rows[0]


def _events(conn, task_id):
    rows = conn.execute('SELECT seq, kind, payload FROM events WHERE task_id=? ORDER BY seq', (task_id,)).fetchall()
    loaded = []
    for row in rows:
        try:
            payload = json.loads(row['payload'])
        except (TypeError, ValueError):
            payload = {}
        loaded.append({'seq': row['seq'], 'kind': row['kind'], 'payload': payload if isinstance(payload, dict) else {}})
    return loaded


def _event_plan(payload, fallback):
    raw = payload.get('plan')
    if not isinstance(raw, str) or not raw:
        return fallback
    try:
        return namespaces.parse(raw)[0]
    except LedgerError:
        return None


def _revision(payload):
    value = payload.get('revision')
    return value if type(value) is int else None


def _recorded_sha(events, plan):
    """revision -> sha from plan.proposed / plan.amended. A later event for the same revision wins."""
    found = {}
    for event in events:
        if event['kind'] not in ('plan.proposed', 'plan.amended'):
            continue
        payload = event['payload']
        if _event_plan(payload, plan) != plan:
            continue
        revision, sha = _revision(payload), payload.get('sha')
        if revision is not None and isinstance(sha, str):
            found[revision] = sha
    return found


def _latest_approval(events, plan):
    """Highest-seq plan.approved whose sha is the one proposed or amended for that revision."""
    recorded = _recorded_sha(events, plan)
    chosen = None
    for event in events:
        if event['kind'] != 'plan.approved':
            continue
        payload = event['payload']
        if _event_plan(payload, plan) != plan:
            continue
        revision, sha = _revision(payload), payload.get('sha')
        if revision is None or recorded.get(revision) != sha:
            continue
        if chosen is None or event['seq'] > chosen['seq']:
            chosen = {'seq': event['seq'], 'revision': revision, 'sha': sha}
    return chosen


def _max_approved_revision(events, plan):
    revisions = [_revision(event['payload']) for event in events
                 if event['kind'] == 'plan.approved' and _event_plan(event['payload'], plan) == plan]
    revisions = [revision for revision in revisions if revision is not None]
    return max(revisions) if revisions else None


def _latest(events, kind, plan):
    chosen = None
    for event in events:
        if event['kind'] != kind or _event_plan(event['payload'], plan) != plan:
            continue
        if chosen is None or event['seq'] > chosen['seq']:
            chosen = event
    return chosen


def _root_here(conn, project_id, plan):
    rows = [row for row in _task_rows(conn, plan) if row['project_id'] == project_id]
    return _prefer_namespaced(rows) if rows else None


def _work_root(conn, work):
    plan = work['plan']
    rows = _task_rows(conn, plan)
    if 'project' in work:
        want = _project_id(work['project'])
        rows = [row for row in rows if row['project_id'] == want]
    projects = []
    for row in rows:
        if row['project_id'] not in projects:
            projects.append(row['project_id'])
    if not rows:
        return None, f'không thấy kế hoạch {plan} trong sổ'
    if len(projects) > 1:
        return None, f'mơ hồ (ambiguous): {plan} có ở {len(projects)} dự án; khai project'
    return _prefer_namespaced(rows), ''


def _ledger_why(conn, work):
    if conn is None:
        return f"không thấy kế hoạch {work['plan']} trong sổ"
    root, why = _work_root(conn, work)
    if root is None:
        return why
    events = _events(conn, root['id'])
    plan, tree = work['plan'], work['tree']
    if work['need'] == 'accepted':
        accepted = _latest(events, 'plan.accepted', plan)
        if accepted is None:
            return 'chưa nghiệm thu'
        if accepted['payload'].get('artifact_sha') != tree:
            return 'nghiệm thu một cây khác cây ghim'
        return ''
    approved = _max_approved_revision(events, plan)
    if approved is None:
        return 'chưa duyệt'
    for milestone in work.get('milestones') or []:
        passed = [event for event in events
                  if event['kind'] == 'milestone.passed' and _event_plan(event['payload'], plan) == plan
                  and event['payload'].get('milestone') == milestone and (_revision(event['payload']) or -1) >= approved]
        if not passed:
            return f'mốc {milestone} chưa qua ở bản duyệt mới nhất'
        latest = max(passed, key=lambda event: event['seq'])
        if latest['payload'].get('artifact_sha') != tree:
            return f'mốc {milestone} qua trên cây khác'
    return ''


def _git(ledger, args):
    try:
        return subprocess.run(['git', '-C', str(ledger.project), *args], capture_output=True)
    except OSError:
        return None


def _git_why(ledger, commit, tree, ref):
    """Read-only git on the ``--project`` repository. The first failing check is the reason."""
    verify = _git(ledger, ['rev-parse', '--verify', '--quiet', commit + '^{commit}'])
    if verify is None or verify.returncode != 0:
        return 'commit không có trong repo'
    shown = _git(ledger, ['rev-parse', commit + '^{tree}'])
    got = shown.stdout.decode('utf-8', 'replace').strip() if shown is not None and shown.returncode == 0 else ''
    if got != tree:
        return 'commit không mang cây ghim'
    ancestor = _git(ledger, ['merge-base', '--is-ancestor', commit, ref])
    if ancestor is None or ancestor.returncode != 0:
        return f'commit không là tổ tiên của {ref}'
    return ''


def _work_view(work, ok, why):
    view = {'plan': work['plan'], 'need': work['need'], 'ok': ok, 'why': why}
    if 'project' in work:
        view = {'plan': work['plan'], 'project': work['project'], 'need': work['need'], 'ok': ok, 'why': why}
    return view


def _plan_result(plan, ref, revision, version, works, reason=None):
    result = {'ok': not reason and all(work['ok'] for work in works), 'plan': plan, 'revision': revision,
              'version': version, 'ref': ref, 'works': works}
    if reason:
        result['reason'] = reason
        result['ok'] = False
    return result


def check(ledger, name, ref='HEAD'):
    """Read-only report. Opens the ledger with ``transaction()`` (mode=ro) and never writes, emits, or creates anything."""
    bare, _anchor = namespaces.parse(name)
    with ledger.transaction() as conn:
        root = _root_here(conn, ledger.project_id, bare) if conn is not None else None
        approval = _latest_approval(_events(conn, root['id']), bare) if root is not None else None
    if root is None:
        return _plan_result(bare, ref, None, None, [], 'không thấy')
    if approval is None:
        return _plan_result(bare, ref, None, None, [], 'not approved')
    from .contract import read_revision
    contract, _sha = read_revision(ledger, root['request_key'], approval['revision'], expect_sha=approval['sha'])
    block = contract.get('release') if isinstance(contract, dict) else None
    if not isinstance(block, dict) or not block.get('works'):
        return _plan_result(bare, ref, approval['revision'], None, [], 'không có khối release')
    views = []
    with ledger.transaction() as conn:
        for work in block['works']:
            why = _ledger_why(conn, work)
            if not why:
                why = _git_why(ledger, work['commit'], work['tree'], ref)
            views.append(_work_view(work, not why, why))
    version = block.get('version') if isinstance(block.get('version'), str) else None
    return _plan_result(bare, ref, approval['revision'], version, views)


def _short(text):
    """Text mode never prints a full 40- or 64-character object id."""
    return _LONG_HASH.sub(lambda match: match.group(0)[:12], text)


def _print_owner(result):
    version = result['version'] if result['version'] is not None else 'không có'
    revision = result['revision'] if result['revision'] is not None else 'không có'
    status = 'ĐẠT' if result['ok'] else 'KHÔNG ĐẠT'
    print(_short(f"Bản phát hành {version} — kế hoạch {result['plan']}, bản duyệt {revision}, kiểm tới {result['ref']}: {status}"))
    if result.get('reason'):
        print(_short('  ' + result['reason']))
    for work in result['works']:
        if work['ok']:
            print(_short(f"  {work['plan']}: đạt"))
        else:
            print(_short(f"  {work['plan']}: không đạt — {work['why']}"))


def main(argv=None):
    """``onecrew release check``. ``argv`` is the full list route() received, including global options and the group word."""
    args = list(sys.argv[1:] if argv is None else argv)
    if 'release' in args:
        args.remove('release')                                          # the group word
    parser = argparse.ArgumentParser(prog='onecrew release', allow_abbrev=False)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--state-root', type=Path)
    sub = parser.add_subparsers(dest='command', required=True)
    one = sub.add_parser('check', allow_abbrev=False)
    one.add_argument('plan')
    one.add_argument('--ref', default='HEAD')
    one.add_argument('--json', action='store_true')
    try:
        parsed = parser.parse_args(args)
    except SystemExit as error:
        return 0 if error.code is None else int(error.code)
    from . import where
    try:
        ledger = Ledger(parsed.project, where.state_root_for(parsed.project, parsed.state_root))
        result = check(ledger, parsed.plan, parsed.ref)
    except LedgerError as error:
        print(str(error), file=sys.stderr)
        if parsed.json:
            print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 1
    if parsed.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        _print_owner(result)
    return 0 if result['ok'] else 1
