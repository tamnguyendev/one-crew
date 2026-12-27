"""The optional ``release`` block of a v2 contract (KHAIBAN).

A release names the works that ship together: each work's plan, the git commit and tree the owner pinned, and whether that work
must be accepted or have named milestones passed on that tree. ``normalize`` checks the block when a contract is written.

``onecrew release check`` and ``release status`` only read the ledger and git. They never write a file, never emit an event, and
never gate approval or acceptance. ``onecrew owner release-accept`` (MOTLENH47) is the owner's: it accepts the listed works and then
the release plan, one ledger write after another; it stops at the first failure and the same command goes on from there.
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

from ..ledger import Ledger, LedgerError, text_field
from . import namespaces

MAX_WORKS = 20
MAX_TRIALS = 20
MAX_LIMITS = 20
_RELEASE_KEYS = {'version', 'previous_tag', 'works', 'trial_milestone', 'known_limits'}
_WORK_KEYS = {'plan', 'project', 'commit', 'tree', 'need', 'milestones', 'trials', 'no_trial_because', 'shown_in_trial'}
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
    if 'shown_in_trial' in value:          # MOTLENH47: one sentence saying what the owner saw of this work in the joint trial
        work['shown_in_trial'] = text_field(value['shown_in_trial'], name + '.shown_in_trial', 300)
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


# ---- MOTLENH47: one acceptance for a whole release ------------------------------------------------------------------------------

INTERNAL_NOTE = 'không có gì để xem, máy đã kiểm'
ACCEPT_REFERENCE_MAX = 300                     # the shortest limit among the writes it makes (an owner verdict's reference)
_STOPS = (LedgerError, sqlite3.Error, OSError, ValueError, subprocess.SubprocessError)      # sqlite3.Error: a held ledger (LedgerBusy), a full disk


def _reader(ledger, project=None):
    from . import lint
    return lint.ReadOnlyLedger(Path(project) if project else ledger.project, ledger.state_root)


def _writer(ledger, project=None):
    return Ledger(Path(project) if project else ledger.project, ledger.state_root)


def _owner_milestones(contract):
    return [m['id'] for m in contract['milestones'] if m['verifier']['type'] == 'owner-manual']


def _not_ready(shown, tree, skip):
    """'' when every milestone outside `skip` passes on exactly `tree`, else why."""
    for view in shown['milestones']:
        if view['id'] in skip: continue
        last = view.get('last_verdict') or {}
        if view['state'] != 'passed' or view.get('stale'): return f"mốc {view['id']} chưa đạt"
        if last.get('artifact_sha') != tree: return f"mốc {view['id']} đạt trên cây khác"
    return ''


def _work_facts(ledger, work):
    from . import plan as plans
    out = {'plan': work['plan'], 'project': work.get('project'), 'need': work['need'], 'tree': work['tree'], 'revision': None,
           'group': 'not_shown', 'state': 'not_ready', 'why': '', 'shown': work.get('shown_in_trial'), 'owner_milestones': [], 'done': False, 'recorded': None}
    try:
        reader = _reader(ledger, work.get('project'))
        shown = plans.show(reader, work['plan'])
        out['revision'], out['done'], out['recorded'] = shown['revision'], shown['status'] == 'accepted', shown.get('recorded_revision')
        owner = _owner_milestones(shown['contract'])
        out['owner_milestones'] = owner
        # internal only by the work's OWN approved contract, never by what the release block says about it
        internal = (shown['status'] in ('approved', 'accepted') and not owner
                    and (shown['contract'].get('owner_gate') or {}).get('acceptance') == 'internal')
        out['group'] = 'internal' if internal else 'shown' if work.get('shown_in_trial') else 'not_shown'
        with reader.transaction() as conn:
            unsettled = _ledger_why(conn, work)
        # in the release repository on purpose (as `release check` does): a work ships only once its commit is merged here
        why = _git_why(ledger, work['commit'], work['tree'], 'HEAD')
        if why: out['why'] = why
        elif work['need'] == 'passed': out.update(state='not_ready' if unsettled else 'machine_only', why=unsettled)
        elif shown['status'] == 'accepted': out.update(state='not_ready' if unsettled else 'accepted', why=unsettled)
        elif shown['status'] != 'approved': out['why'] = f"kế hoạch đang {shown['status']}"
        else:
            out['why'] = _not_ready(shown, work['tree'], set(owner))
            if not out['why']: out['state'] = 'ready'
    except _STOPS as error:
        out['why'] = str(error)[:300]
    return out


def page_blockers(items, project_id, mine, revisions=None):
    # Why one project's batch page may not be confirmed with this release. `mine` = {(project id, plan): tree};
    # `revisions` = {(project id, plan): the revision this status shows}: an 'internal' item of another revision blocks.
    # A 'recorded' item only marks a revision as seen (plan.batch_confirm); only 'internal' items are accepted.
    found = []
    for item in items:
        plan = namespaces.parse(item['plan'])[0]
        tree = mine.get((project_id, plan))
        if tree is None: found.append(f'trang gộp có việc ngoài bản phát hành: {plan}')
        elif item['type'] == 'internal' and item['artifact'] != tree: found.append(f'trang gộp sẽ nghiệm thu {plan} trên cây khác cây ghim')
        elif item['type'] == 'internal' and revisions is not None and item['revision'] != revisions.get((project_id, plan)):
            found.append(f'trang gộp sẽ nghiệm thu {plan} bản {item["revision"]}, khác bản đang hiện')
    return found


def _accept_would_refuse(reader, plan):
    # accept's own refusals that are not about milestones (open findings, work with no delegation), asked before anything is written
    from . import plan as plans
    from .findings import list_findings
    try:
        with reader.transaction() as conn:
            state = plans.anchor_events(reader, conn, plan)
            plans._refuse_undelegated(reader, conn, state['task_id'], plans.load(reader, state, state['latest'])[0])
        found = list_findings(reader, plan, task_id=state['task_id'], open_only=True)
    except _STOPS as error:
        return str(error)[:300]
    return 'còn vấn đề đang mở: ' + ', '.join(f['id'] for f in found) if found else ''


def status(ledger, name, artifact_sha):
    """Read only: what one release acceptance would do now, what stops it, and the pin the owner's command repeats."""
    from . import plan as plans, report
    bare, _anchor = namespaces.parse(name)
    reader = _reader(ledger)
    shown = plans.show(reader, bare)
    block = shown['contract'].get('release')
    if not isinstance(block, dict) or not block.get('works'): raise LedgerError(f'Plan {bare} has no release block.')
    blockers = []
    accepted = shown['status'] == 'accepted'
    trial = block.get('trial_milestone')
    owner = _owner_milestones(shown['contract'])
    if accepted:
        with reader.transaction() as conn:
            if _ledger_why(conn, {'plan': bare, 'need': 'accepted', 'tree': artifact_sha, 'project': str(ledger.project)}):
                blockers.append(f'{bare}: đã nghiệm thu một cây khác')
    elif shown['status'] != 'approved':
        blockers.append(f"{bare}: kế hoạch đang {shown['status']}")
    else:
        why = _not_ready(shown, artifact_sha, set(owner))
        if why: blockers.append(f'{bare}: {why}')
    if set(owner) - {trial}: blockers.append(f'{bare}: có mốc chủ thử ngoài mốc thử gộp ({", ".join(sorted(set(owner) - {trial}))})')

    works = [_work_facts(ledger, work) for work in block['works']]
    for w in works:
        if w['state'] == 'not_ready': blockers.append(f"{w['plan']}: {w['why']}")
        elif w['group'] == 'not_shown' and w['state'] == 'ready':
            blockers.append(f"{w['plan']}: tính năng nhìn thấy được mà chưa cho bạn xem; không gộp, nghiệm thu riêng trước")

    if not accepted:
        why = _accept_would_refuse(reader, bare)
        if why: blockers.append(f'{bare}: {why}')
    for w in works:      # every work this command, or the batch page it confirms, would accept
        if not (w['state'] == 'ready' and w['group'] != 'not_shown' or w['state'] == 'machine_only' and w['group'] == 'internal'): continue
        try: why = _accept_would_refuse(_reader(ledger, w['project']), w['plan'])
        except _STOPS as error: why = str(error)[:300]
        if why: blockers.append(f"{w['plan']}: {why}")

    mine = {(reader.project_id, bare): artifact_sha}      # by (project, plan): the same name in another project is another plan
    revisions = {(reader.project_id, bare): shown['revision']}
    for w in works:
        try:
            key = (_reader(ledger, w['project']).project_id, w['plan'])
            mine[key], revisions[key] = w['tree'], w['revision']
        except _STOPS: pass                               # that work is already not ready above
    pages, seen, on_page = [], set(), set()
    for project in [None] + [w['project'] for w in works]:
        try: page = _reader(ledger, project)
        except _STOPS as error:
            blockers.append(f'không mở được dự án {project}: {error}'); continue
        if page.project_id in seen: continue
        seen.add(page.project_id)
        items = report.batch_items(ledger.state_root, page.project_id)
        blockers += page_blockers(items, page.project_id, mine, revisions)
        on_page |= {(page.project_id, namespaces.parse(item['plan'])[0]) for item in items if item['type'] == 'internal'}
        if items: pages.append({'project': project, 'lines': [item['line'] for item in items], 'page_sha': report.page_sha(items)})

    # A work that ships on its machine milestones alone is accepted too once it is on the batch page. The owner saw that or did not, so it is pinned;
    # it stays true after the acceptance, so the same command still resumes. A revision the machine recorded meanwhile is pinned the same way.
    # So is the group of each work: one said to be left out (not approved yet) may not come in later under the same sha.
    by_page = []
    for w in works:
        if w.get('need') != 'passed' or w['group'] != 'internal': continue
        try: by_page.append([w['project'], w['plan'], bool(w.get('done') or (_reader(ledger, w['project']).project_id, w['plan']) in on_page)])
        except _STOPS: by_page.append([w['project'], w['plan'], None])
    pin = {'plan': bare, 'artifact': artifact_sha, 'release': block, 'by_page': by_page,
           'revisions': [[bare, shown['revision'], shown.get('recorded_revision')]] + [[w['plan'], w['revision'], w.get('recorded'), w['group']] for w in works]}
    return {'plan': bare, 'revision': shown['revision'], 'version': block.get('version'), 'artifact_sha': artifact_sha, 'accepted': accepted,
            'trial_milestone': trial, 'works': works, 'pages': pages, 'blockers': blockers, 'ok': not blockers,
            'status_sha': hashlib.sha256(json.dumps(pin, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()}


def listed(view):
    """One line per work, by name: what the owner's one sentence covers and what it does not."""
    lines = []
    for w in view['works']:
        if w['group'] == 'internal': what = INTERNAL_NOTE
        elif w['group'] == 'shown': what = 'bạn đã xem: ' + w['shown']
        else: what = 'CHƯA cho bạn xem: không nằm trong lần nghiệm thu này'
        if w['state'] == 'accepted': what += ' (đã nghiệm thu từ trước)'
        elif w['state'] == 'machine_only': what += ' (bản phát hành chỉ cần mốc máy đạt)'
        elif w['state'] == 'not_ready': what += ' (chưa sẵn sàng: ' + w['why'] + ')'
        lines.append(f"  {w['plan']}: {what}")
    return lines


def _owner_pass(ledger, plan, milestones, tree, release, by, reference, revision, wrote):
    from . import plan as plans, verdict
    for view in plans.show(ledger, plan)['milestones']:
        if view['id'] not in milestones: continue
        if view['state'] == 'passed' and (view.get('last_verdict') or {}).get('artifact_sha') == tree: continue
        receipt = f"Release acceptance of {release}: {plan} {view['id']} on {tree}. Owner: {reference}\n".encode('utf-8')
        verdict.record(ledger, plan, view['id'], 'pass', by, None, tree, receipt, reference, expected_revision=revision)
        wrote.append(f"lượt đạt {plan} {view['id']}")


def _same_revision(now, plan, revision):
    """Before a step uses anything recorded for a plan: it is still the revision `release status` showed."""
    if now['revision'] != revision:
        raise LedgerError(f'kế hoạch {plan} đã có bản {now["revision"]}, khác bản {revision} mà `release status` đã hiện; bước này không ghi gì')


def _accept_work(led, work, release, by, reference, wrote):
    """One listed work: its owner passes and its acceptance, each write tied to the shown revision."""
    from . import plan as plans
    now = plans.show(led, work['plan'])
    _same_revision(now, work['plan'], work['revision'])
    if now['status'] == 'accepted':      # the batch page, or someone meanwhile: only on the pinned tree
        with _reader(led).transaction() as conn:
            wrong = _ledger_why(conn, dict(work, project=str(led.project)))
        if wrong: raise LedgerError(wrong)
        return
    _owner_pass(led, work['plan'], work['owner_milestones'], work['tree'], release, by, reference, work['revision'], wrote)
    plans.accept(led, work['plan'], by, reference, work['tree'], expected_revision=work['revision'])
    wrote.append('nghiệm thu ' + work['plan'])


def _accept_release_plan(ledger, view, artifact_sha, by, reference, wrote):
    from . import plan as plans
    bare, revision = view['plan'], view['revision']
    _same_revision(plans.show(ledger, bare), bare, revision)
    _owner_pass(ledger, bare, [view['trial_milestone']], artifact_sha, bare, by, reference, revision, wrote)
    plans.accept(ledger, bare, by, reference, artifact_sha, expected_revision=revision)
    wrote.append('nghiệm thu ' + bare)


def _confirm_page(led, page, by, reference, wrote):
    """The batch page `release status` showed, and only it: its sha binds every item's plan, revision and tree, and batch_confirm
    compares it again under the write lock."""
    from . import plan as plans, report
    items = report.batch_items(led.state_root, led.project_id)
    if not items or report.page_sha(items) != page['page_sha']: raise LedgerError('the batch page changed while accepting')
    result = plans.batch_confirm(led, by, reference, page['page_sha'])
    wrote.extend(f"đánh dấu đã xem {r['plan']} bản {r['revision']} (trang gộp)" for r in result['seen'])
    wrote.extend(f"nghiệm thu {r['plan']} (trang gộp)" for r in result['accepted'])
    if result['refused']:
        kind = sqlite3.OperationalError if any(r.get('ledger') for r in result['refused']) else LedgerError      # the stop message then warns
        raise kind('; '.join(f"{r['plan']}: {r['why']}" for r in result['refused']))


def stop_message(label, error, done, rest, wrote):
    """What the owner reads when the acceptance stops after it started writing."""
    return (f"Stopped at: {label}: {error}. Done: {', '.join(done) or 'nothing'}. Not done: {', '.join(rest)}. "
            f"Written in this run: {', '.join(wrote) or 'nothing'}. Run the same command again: it skips what is accepted and reuses a "
            "recorded owner pass while that plan's revision and the tree are unchanged; if a plan has a new revision the command is "
            "refused, then read `release status` again and use its new --status-sha."
            + (' The ledger was busy or could not be used, so more may have been written than is listed: read `release status`.' if isinstance(error, sqlite3.Error) else ''))


def run_steps(steps, wrote):
    """Run the (label, step) pairs in order: (labels done, [], None), or at the first failure (labels done, labels not done, what the owner reads)."""
    done = []
    for index, (label, step) in enumerate(steps):
        try:
            step()
        except _STOPS as error:
            rest = [item[0] for item in steps[index:]]
            return done, rest, stop_message(label, error, done, rest, wrote)
        done.append(label)
    return done, [], None


def rule_problem(projects):
    ''''' if every project's own Claude Code settings deny an assistant the release acceptance, else what is wrong and what the
    owner does. A settings file that cannot be read counts as no rule (fail closed).'''
    from . import install
    missing = []
    for project in dict.fromkeys(str(p) for p in projects):
        rules = []
        for name in ('settings.json', 'settings.local.json'):
            data, bad = install.read_settings(Path(project) / '.claude' / name)
            if bad: return f'không đọc được luật chặn của dự án {project} ({bad}). Sửa tệp đó rồi chạy lại.'
            allowed = data.get('permissions')
            deny = allowed.get('deny') if isinstance(allowed, dict) else None
            rules += deny if isinstance(deny, list) else []
        if any(rule not in rules for rule in install.RELEASE_DENY): missing.append(project)
    if not missing: return ''
    return ('dự án chưa có luật chặn trợ lý chạy release-accept: ' + ', '.join(missing) + '. Bạn chạy `onecrew init --project <dự án>` '
            'trong cửa sổ của mình cho từng dự án đó, rồi chạy lại lệnh này')


def accept_release(ledger, name, by, reference, artifact_sha, status_sha):
    """The owner's one acceptance. Every check happens before the first write; after that it stops at the first failure and says
    what was done. Running the same command again skips what is done."""
    from . import plan as plans
    plans.require_owner(by, 'Accepting a release')
    text_field(reference, 'reference', ACCEPT_REFERENCE_MAX)
    view = status(ledger, name, artifact_sha)
    if view['status_sha'] != status_sha:
        raise LedgerError('Cannot accept the release: what `release status` showed has changed (--status-sha differs). Nothing was written. Read `release status` again.')
    problem = rule_problem([ledger.project] + [w['project'] for w in view['works'] if w['project']])
    if problem:
        raise LedgerError('Cannot accept the release: ' + problem + '. Nothing was written.')
    if view['blockers']:
        raise LedgerError('Cannot accept the release: ' + '; '.join(view['blockers']) + '. Nothing was written.')
    bare = view['plan']
    steps, wrote = [], []
    for page in view['pages']:
        def confirm(page=page):
            _confirm_page(_writer(ledger, page['project']), page, by, reference, wrote)
        steps.append(('xác nhận trang gộp' + (f" ({page['project']})" if page['project'] else ''), confirm))
    for work in view['works']:
        if work['need'] != 'accepted' or work['state'] != 'ready' or work['group'] == 'not_shown': continue

        def one(work=work):
            _accept_work(_writer(ledger, work['project']), work, bare, by, reference, wrote)
        steps.append(('nghiệm thu ' + work['plan'], one))
    if not view['accepted']:
        def release_plan():
            _accept_release_plan(ledger, view, artifact_sha, by, reference, wrote)
        steps.append(('nghiệm thu bản phát hành ' + bare, release_plan))
    from . import cost_review
    with cost_review.once():          # one command, several acceptances: no token look per plan, one line says how to look later
        done, rest, error = run_steps(steps, wrote)
    if error:
        return {'release_accepted': None, 'plan': bare, 'done': done, 'not_done': rest, 'written': wrote, 'listed': listed(view), 'error': error}
    return {'release_accepted': bare, 'plan': bare, 'revision': view['revision'], 'done': done, 'not_done': [], 'listed': listed(view)}


def _print_status(view):
    print(_short(f"Bản phát hành {view['version']} — kế hoạch {view['plan']}, bản {view['revision']}" + (' (đã nghiệm thu)' if view['accepted'] else '')))
    for line in listed(view): print(_short(line))
    for page in view['pages']:
        print('Trang gộp, được xác nhận cùng lời nghiệm thu:')
        for line in page['lines']: print(_short('  ' + line))
    for why in view['blockers']: print(_short('  CHƯA ĐƯỢC: ' + why))
    print('status-sha: ' + view['status_sha'])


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
    """``onecrew release check|status|accept``. ``argv`` is the full list route() received, including global options and the group word."""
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
    two = sub.add_parser('status', allow_abbrev=False)
    two.add_argument('plan'); two.add_argument('--artifact-sha', required=True); two.add_argument('--json', action='store_true')
    three = sub.add_parser('accept', allow_abbrev=False, help='The owner only: `onecrew owner release-accept`.')
    three.add_argument('plan'); three.add_argument('--by', required=True); three.add_argument('--reference', required=True)
    three.add_argument('--artifact-sha', required=True); three.add_argument('--status-sha', required=True)
    try:
        parsed = parser.parse_args(args)
    except SystemExit as error:
        return 0 if error.code is None else int(error.code)
    from . import where
    if parsed.command != 'check':
        try:
            state = where.state_root_for(parsed.project, parsed.state_root)
            if parsed.command == 'status':
                from . import lint
                view = status(lint.ReadOnlyLedger(parsed.project, state), parsed.plan, parsed.artifact_sha)
                if parsed.json: print(json.dumps(view, ensure_ascii=False))
                else: _print_status(view)
                return 0 if view['ok'] else 1
            from .plan import require_owner
            require_owner(parsed.by, 'Accepting a release')        # before any ledger is opened for writing
            result = accept_release(Ledger(parsed.project, state), parsed.plan, parsed.by, parsed.reference, parsed.artifact_sha, parsed.status_sha)
        except _STOPS as error:
            hint = ' Mở cửa sổ PowerShell riêng (ngoài IDE) rồi chạy lại.' if parsed.command == 'accept' and 'refused' in str(error) else ''
            print(json.dumps({'error': str(error) + hint, 'type': type(error).__name__}, ensure_ascii=False))
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result['not_done'] else 0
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
