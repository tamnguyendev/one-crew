"""Plan lifecycle on the v1 ledger. State is never stored in the contract file: it is derived from events on an "anchor" task
(`plan:<name>`, an audit job that is never started), so the only writers of approved/accepted are approve() and accept() below.

OneCrew has no model here. It compares what the owner agreed (the revision) with what was observed (verdicts, receipts).
"""
from contextlib import contextmanager
import json
import os
import sqlite3
import subprocess
from pathlib import Path

from ..ledger import LedgerBusy, LedgerError, after_record, canonical, content_hash, key_field, text_field, utcnow
from . import contract as contracts, namespaces
from .ownership import session_info

ANCHOR = 'plan:'
KINDS = ('plan.proposed', 'plan.amended', 'plan.approved', 'plan.accepted', 'verdict.recorded', 'milestone.passed',
         'milestone.failed', 'milestone.stopped', 'attention.exceeded', 'dispatch.refused_no_plan', 'verdict.receipt_issued', 'plan.advised', 'plan.gaps_answered')
# Class-B kinds the projector also reads, but which exist only on `plan-ns:` roots (W30c): kept apart from KINDS, the class-0/A set a
# `plan:` anchor may carry (00 section 6.1, T13a). compat.check_write refuses them on a `plan:` anchor.
NS_KINDS = ('plan.closed',)
BASELINE_KIND = 'plan.baseline_recorded'       # P1-D: class A; the old reader ignores it, the new one reads it when base_artifact is missing
RECORD_KIND, SEEN_KIND = 'plan.amend_recorded', 'plan.batch_seen'     # BAMTHAT: a machine record (never an approval); the owner saw it
# a recorded revision takes over only these: never who, their words or their session
CARRIED = ('plan', 'chosen', 'ticked', 'at', 'recorded_at', 'base_artifact', 'base_tracked', 'baseline', 'sides', 'side_words')
BASELINE_CARRIED = ('plan', 'revision', 'from_commit', 'tree', 'source')
# DUYETMUC47: the owner's copy of the check files and the turns of the lead and the advisor; plan-ns roots only
PINS_KIND, TURN_KIND = 'plan.inputs_pinned', 'plan.exchange_turn'
READ_KINDS = KINDS + NS_KINDS + ('unknown.closed',) + (BASELINE_KIND, 'plan.goal_pinned', 'verdict.run_started', RECORD_KIND, SEEN_KIND, PINS_KIND, TURN_KIND)
OWNER_ACTORS = ('user', 'owner')
# DONGVIEC: `onecrew owner close` marks its plan.closed with closed_by=owner_close; the stop answer's plan.closed has no such field
CLOSED_BY_OWNER = 'owner_close'
CLOSABLE = ('proposed', 'approved', 'stopped_with_report')


def require_owner(by, what):
    """Approval and acceptance are the owner's. `--by owner` is a claim, so an entry shell that declares an AI actor
    (ONECREW_ACTOR=claude|codex|...) is refused too; hooks and permission rules (L2) are what makes this hard to bypass."""
    if by != 'owner': raise LedgerError(f'{what} is the owner\'s decision: pass --by owner. No other actor can do it.')
    actor = os.environ.get('ONECREW_ACTOR')
    if actor and actor not in OWNER_ACTORS:
        raise LedgerError(f'{what} refused: this shell declares ONECREW_ACTOR={actor}, and an AI cannot approve or accept.')
    from .ownership import refuse_in_ai_session
    refuse_in_ai_session(what)                      # C11: also when plan.approve is called as a function or plan_cli is run without the router


def refuse_owner_author(author):
    """An AI session cannot put the owner's name on a revision it writes (the author decides whether step 0 evidence may be a statement)."""
    from .ownership import in_ai_session
    if author in OWNER_ACTORS and in_ai_session():
        raise LedgerError(f'author "{author}" refused: this process runs inside an AI tool session; an AI writes under its own name.')


def emit(ledger, conn, task_id, kind, payload):
    # W11a: a `plan:` anchor is a root the old version reads. Only class 0/A events, and class-0 payloads that keep every old field,
    # may be written there (00 §6.1). The guard is a no-op on plan-ns: roots and on non-plan tasks.
    row = conn.execute('SELECT request_key FROM tasks WHERE id=?', (task_id,)).fetchone()
    if row is not None:
        from . import compat
        compat.check_write(kind, payload, row['request_key'])
    ledger._event(conn, task_id, kind, dict(payload, at=utcnow()))


# ---- derived state ---------------------------------------------------------------------------------------------------

def derive(ledger, conn, name):
    """State of plan `name` from the anchor task's events, or None when there is no such plan."""
    if conn is None: return None
    row = namespaces.resolve(ledger, conn, name)
    if not row: return None
    state = {'name': namespaces.parse(row['request_key'])[0], 'selector': row['request_key'], 'anchor': row['request_key'],
             'task_id': row['id'], 'revisions': {}, 'latest': 0, 'approved': None, 'accepted': None, 'verdicts': [],
             'stopped': {}, 'issued': set(), 'issued_seq': {}, 'issued_at': {}, 'run_starts': {}, 'run_receipts': {}, 'receipt_runs': {}, 'policy_epoch': None, 'exceeded': 0, 'advice': {},
             'owner_approved': None, 'owner_approval_seq': None, 'recorded': [], 'batch_seen': set(), 'owner_approvals': {},
             'advised_all': [], 'gap_answers': [], 'pins': {}, 'exchange': [], 'closed_unknowns': {}, 'reviews': [], 'reads': 0}
    from . import policy_epoch
    state['policy_epoch'] = policy_epoch.seq(conn, row['id'])          # dev22 (A-lite): the plan's epoch for the running checkout policy
    marks = ','.join('?' * len(READ_KINDS))
    declared = False
    for event in conn.execute(f'SELECT seq,kind,payload,created_at FROM events WHERE task_id=? AND kind IN ({marks}) ORDER BY seq', (row['id'], *READ_KINDS)):
        kind, p = event['kind'], json.loads(event['payload'])
        if kind in ('plan.proposed', 'plan.amended'):
            if kind == 'plan.proposed' and not declared:
                declared = True
                namespaces.check_workflow(p)
                state.update({key: p[key] for key in ('workflow_version', 'capabilities') if key in p})
            state['revisions'][p['revision']] = p
            state['latest'] = max(state['latest'], p['revision'])
        elif kind == 'plan.approved':
            # the ledger's own time of the approval row is provenance even when an old build's payload carries no 'at'
            state['approved'] = dict(p, recorded_at=event['created_at']) if event['created_at'] and not p.get('at') else p
            state['owner_approved'], state['owner_approval_seq'] = state['approved'], event['seq']
            # COVAN: a revision the owner approved (this event's sha is that revision's sha) has a known source; plan.approved is written by plan.approve only
            if p.get('sha') and state['revisions'].get(p.get('revision'), {}).get('sha') == p['sha']:
                state['owner_approvals'][p['revision']] = p['sha']
        elif kind == RECORD_KIND:      # runs on the earlier approval; owner_approved stays
            owner = state['owner_approved']
            if (owner and owner['revision'] == p.get('owner_revision') and p.get('owner_approval_seq') == state['owner_approval_seq']
                    and state['revisions'].get(p.get('revision'), {}).get('sha') == p.get('sha')):
                carried = {k: owner[k] for k in CARRIED if k in owner}
                if 'baseline' in carried: carried['baseline'] = _bare_baseline(carried['baseline'])
                state['approved'] = {**carried, 'revision': p['revision'], 'sha': p['sha'],
                                     'recorded': True, 'by': 'machine', 'based_on_owner_revision': owner['revision']}
                state['recorded'].append(dict(p, seq=event['seq']))
        elif kind == SEEN_KIND: state['batch_seen'].add(p.get('revision'))
        elif kind == PINS_KIND: state['pins'][p.get('revision')] = p.get('files')
        elif kind == TURN_KIND: state['exchange'].append(dict(p, seq=event['seq']))
        elif kind == 'unknown.closed': state['closed_unknowns'][p.get('unknown')] = p
        elif kind == 'plan.goal_pinned':
            state['goal_pin'] = dict(p, seq=event['seq'])
            state['advice'].pop(1, None)
        elif kind == BASELINE_KIND:
            if state['approved'] is not None and p.get('revision') == state['approved'].get('revision'):
                recorded = state['approved'].get('recorded')
                state['approved'] = dict(state['approved'], baseline=_bare_baseline(p) if recorded else p)
                if not recorded: state['owner_approved'] = state['approved']
        elif kind == 'plan.accepted': state['accepted'] = p
        # DONGVIEC: a plan the owner closed with `owner close` (closed_by owner_close) is closed whatever its capabilities; the stop answer's
        # plan.closed keeps counting on an engine root only, as before
        elif kind == 'plan.closed' and (namespaces.has_capability(state, 'sequential-engine') or p.get('closed_by') == CLOSED_BY_OWNER): state['closed'] = p
        elif kind == 'verdict.run_started' and p.get('run_id'):
            label = p.get('plan')
            if label == state['selector']:
                label = state['name']
            origin = (label if isinstance(label, str) else None, p.get('revision'), p.get('milestone'), p.get('kind'))
            state['run_starts'].setdefault(p['run_id'], set()).add(origin)
        elif kind == 'verdict.receipt_issued':
            if p.get('run_id'):
                state['run_receipts'].setdefault(p['run_id'], set()).add(p['receipt'])
                state['receipt_runs'].setdefault(p['receipt'], set()).add(p['run_id'])
            state['issued'].add((p['revision'], p['milestone'], p['receipt']))
            state['issued_seq'][(p['revision'], p['milestone'])] = event['seq']      # the latest issuance, to tell a receipt that still waits for its verdict
            state['issued_at'].setdefault(p['receipt'], event['seq'])                # dev22 (A-lite): when the evidence was made, for the policy epoch
        elif kind == 'verdict.recorded': state['verdicts'].append(dict(p, seq=event['seq']))
        elif kind == 'milestone.stopped': state['stopped'][p['revision']] = p
        elif kind == 'attention.exceeded': state['exceeded'] += 1
        elif kind == 'plan.advised':
            state['advice'][p['revision']] = p       # the latest advice of a revision; it informs, it never decides
            state['advised_all'].append((p.get('revision'), p.get('usable'), p.get('receipt')))
            if p.get('usable') is True and isinstance(p.get('gaps'), list): state['reviews'].append(p)
            if p.get('asked') and p.get('usable') is True: state['reads'] += 1      # D2: no usable review, no round
        elif kind == 'plan.gaps_answered': state['gap_answers'].append(p)   # every answer, in order; one per gap is chosen when shown
    state['status'] = status(state)
    return state


def _bare_baseline(baseline):
    """A recorded revision keeps which tree, not who."""
    return {k: baseline[k] for k in BASELINE_CARRIED if k in baseline}


def status(state):
    if state.get('closed'): return 'closed'
    latest = state['latest']
    if not latest: return 'proposed'
    if state['accepted'] and state['accepted']['revision'] == latest: return 'accepted'
    if latest in state['stopped']: return 'stopped_with_report'
    approved = state['approved']
    if approved and approved['revision'] == latest and approved['sha'] == state['revisions'][latest]['sha']: return 'approved'
    return 'proposed'


def load(ledger, state, revision=None):
    """(contract, sha) of a revision, re-hashed against the sha the ledger recorded."""
    revision = revision or state['latest']
    if revision not in state['revisions']: raise LedgerError(f'Plan {state["name"]} has no revision {revision}.')
    return contracts.read_revision(ledger, state.get('selector', state['name']), revision, state['revisions'][revision]['sha'])


def _signature(milestone, contract):
    """What a verdict was about, apart from the artifact, as canonical JSON: the title, the verifier (type and config), the output ids the milestone
    covers and the full text of each of those outputs in `contract`. Adding, dropping or rewording a covered output changes it, so the milestone runs
    again; an output the milestone does not cover is not in it, so rewording that one costs the milestone nothing."""
    texts = dict(zip(contracts.output_ids(contract['output']), contract['output']))
    covers = sorted(set(milestone.get('covers') or []))
    return canonical({'title': milestone['title'], 'verifier': milestone['verifier'], 'covers': covers, 'outputs': {oid: texts.get(oid) for oid in covers}})


def covers(ledger, verdict_artifact, current, kind, neutral):
    """Does a verdict observed on `verdict_artifact` still speak for `current`? 'same'; 'neutral' when the two trees differ only in paths
    matching scope.neutral (a command milestone only: a reviewer or an owner looked at those very files) and no submodule moved to another
    commit, even one whose path scope.neutral names; else None."""
    if verdict_artifact == current: return 'same'
    if kind != 'command' or not neutral or ledger is None: return None
    from .verifiers import command
    try:
        paths = command.changed_paths(ledger.project, verdict_artifact, current)
        if command.submodule_paths(ledger.project, verdict_artifact, current): return None      # a submodule that moved is never neutral, wherever its path is
    except (LedgerError, OSError, subprocess.SubprocessError):
        return None
    return 'neutral' if paths and all(contracts.neutral_match(p, neutral) for p in paths) else None


def _receipt_origin(ledger, state, milestone, candidate):
    """Check the immutable receipt against this root's publication and attempt, including conflicting records."""
    from ..snapshots import Snapshots
    from .verdict import KINDS, _result, integrity_result
    from .verifiers import port
    ref = candidate.get('receipt')
    try:
        body = json.loads(Snapshots(ledger.state_root).read_blob(ref))
    except (OSError, ValueError, LedgerError):
        return 'missing', 'Thiếu biên nhận có thể xác minh.'
    if not isinstance(body, dict):
        return 'missing', 'Thiếu nội dung biên nhận.'
    rev, mid = candidate['revision'], milestone['id']
    keys = ('plan', 'revision', 'plan_sha', 'milestone', 'artifact_sha')
    expected = (state['name'], rev, state['revisions'][rev]['sha'], mid, candidate.get('artifact_sha'))
    if any(k not in body for k in keys):
        return 'missing', 'Biên nhận cũ thiếu liên kết với công việc hoặc phép kiểm.'
    if tuple(body[k] for k in keys) != expected:
        return 'conflicting', 'Biên nhận mâu thuẫn với công việc, phiên bản, mốc hoặc artifact.'
    kind = milestone['verifier']['type']
    if body.get('kind') != (KINDS.get(kind) or port.receipt_kind(kind)):
        return 'conflicting', 'Loại biên nhận khác bộ kiểm của mốc.'
    others = [v for v in state['verdicts'] if v.get('receipt') == ref]
    if any(tuple(v.get(k) for k in keys) != expected or v.get('result') != candidate['result'] or v.get('by') != kind for v in others):
        return 'conflicting', 'Các bản ghi cùng biên nhận mâu thuẫn.'
    if (rev, mid, ref) not in state['issued'] or not state['receipt_runs'].get(ref):
        return 'missing', 'Thiếu liên kết từ biên nhận đến lượt kiểm đã phát hành.'
    if any(r == ref and (revision, milestone_id) != (rev, mid) for revision, milestone_id, r in state['issued']):
        return 'conflicting', 'Một biên nhận được gắn với nhiều phiên bản hoặc mốc.'
    identity = (state['name'], rev, mid, kind)
    for run in state['receipt_runs'][ref]:
        starts = state['run_starts'].get(run)
        if not starts:
            return 'missing', 'Thiếu lượt kiểm đã phát hành biên nhận.'
        if starts != {identity} or state['run_receipts'][run] != {ref}:
            return 'conflicting', 'Định danh lượt kiểm gắn với bằng chứng mâu thuẫn.'
    if kind == 'command' and body.get('argv') != milestone['verifier']['config']['argv']:
        return 'stale', 'Cấu hình lệnh kiểm đã đổi.'
    if kind == 'reviewer' and body.get('config') != milestone['verifier']['config']:
        return 'stale', 'Tiêu chí hoặc cấu hình reviewer đã đổi.'
    try:
        result = integrity_result(_result(kind, body), candidate.get('test_integrity'))
    except (ValueError, TypeError, KeyError, LedgerError):
        return 'missing', 'Thiếu kết quả của phép kiểm.'
    if result != candidate['result']:
        return 'conflicting', 'Kết quả đã ghi mâu thuẫn với biên nhận.'
    return None


def _covers_inputs(ledger, milestone, candidate, artifact, keep_history=False):
    """A command milestone with declared inputs: does its pass still speak for those inputs? (how, reasons). Only they, the .gitattributes above them and the program it started count;
    a change elsewhere in the tree does not. `artifact` given: judged inside that tree. Else on the working files, storing nothing in the project."""
    from .verifiers import command
    from ..snapshots import Snapshots
    inputs = contracts.verifier_inputs(milestone)
    try:
        body = json.loads(Snapshots(ledger.state_root).read_blob(candidate['receipt']))
        scope = body.get('input_scope')
    except (LedgerError, OSError, ValueError, AttributeError):
        return None, ['the receipt cannot be read']
    if not command.policy_current(body):               # 2.5.0.dev24: the one checkout-policy rule of every sink, inputs receipts too
        return None, ['the receipt was made under another checkout policy']
    if not isinstance(scope, dict) or scope.get('paths') != inputs:
        return None, ['the receipt was not made on these inputs']
    try:
        if artifact is not None:
            current = command.scoped_of_tree(ledger.project, artifact, inputs)
        else:
            with command.leaves_no_objects():
                current = command.scoped_tree(ledger.project, inputs)
    except (LedgerError, OSError, subprocess.SubprocessError) as error:
        return None, ['the inputs cannot be read: ' + str(error)[:200]]
    if current != candidate['artifact_sha']: return None, ['a declared input changed']
    if keep_history: return 'same', []                 # an accepted plan keeps its history (the program is judged on plans on their way)
    # review of dev24c (P1): the one program rule (program, Python packages, env_inputs) of every command receipt; the environment is made the way
    # the run made it, from the folder it ran in (its cwd)
    why = command.program_reasons(body, ledger.project, milestone['verifier']['config'].get('env_inputs'))
    if not why and 'program' not in body:              # an inputs receipt of this policy always names it
        why = ['the receipt does not name the program it ran: run the milestone again']
    return (None, why) if why else ('same', [])


def _env_inputs_outside(ledger, contract):
    """review of dev24b/c (P2): env_inputs are outside the project's repository and name different places, judged after resolving (`..`, case on
    Windows, links, junctions), as the run judges them."""
    from .verifiers import command
    for m in contract['milestones']:
        declared = ((m.get('verifier') or {}).get('config') or {}).get('env_inputs')
        if not declared: continue
        inside = command.env_inputs_inside(declared, ledger.project)
        if inside: raise LedgerError(f"{m['id']}.env_inputs: {inside} is inside the repository (or holds it); a file of the repository goes in inputs.")
        twice = command.env_inputs_twice(declared)
        if twice: raise LedgerError(f"{m['id']}.env_inputs: {twice} is the same place as another env_input.")


def _program_reasons(ledger, milestone, candidate, *, quick=False):
    """review of dev24c (P1): command.program_reasons on the receipt of a pass; a receipt that cannot be read is not current. `quick`: the program
    file only (command.program_reasons(quick=True))."""
    from .verifiers import command
    from ..snapshots import Snapshots
    try:
        body = json.loads(Snapshots(ledger.state_root).read_blob(candidate['receipt']))
    except (LedgerError, OSError, ValueError, TypeError, KeyError):
        return ['the receipt cannot be read']
    return command.program_reasons(body, ledger.project, milestone['verifier']['config'].get('env_inputs'), quick=quick)


ORDER_NOTE = 'Mốc cũ vẫn cho chạy mốc sau. Kiểm lại một lần trên cây cuối trước khi nghiệm thu.'


def program_stale(ledger, contract, state, revision):
    """UIMOCK rev 9 (UI58 on the development ledger, 23/11): the program rule of milestone_views alone, for the readers that never hash the
    project (the tracking list, the task page's tiles, plan digest). A command pass whose program or Python packages changed since it ran
    (_program_reasons) is not current whatever the project's tree is, so a ledger-only view must not count it or point past it. It reads the
    receipt and the program FILE only (quick: no Python environment, no env_inputs, no project), so a first read stays fast; a pass it does not
    find stale is not proven current (the task page's full comparison decides, "Xem sâu"). -> {milestone id: [reasons]} for the passes it finds
    stale (milestones judged by their declared inputs are left to the full comparison, as milestone_views leaves them to _covers_inputs)."""
    if state.get('status') in ('accepted', 'closed') or ledger is None or not getattr(ledger, 'project', None): return {}
    final, found = contracts.delivery_milestone(contract), {}
    for m in contract['milestones']:
        if m['verifier']['type'] != 'command' or (m['id'] != final and contracts.verifier_inputs(m)): continue
        mine = [v for v in state['verdicts'] if v['revision'] == revision and v['milestone'] == m['id']]
        if not mine or mine[-1]['result'] != 'pass': continue
        why = _program_reasons(ledger, m, mine[-1], quick=True)
        if why: found[m['id']] = list(why)
    return found


def mark_program_stale(contract, views, found):
    """Mark the ledger-only `views` of the passes program_stale(...) found, as milestone_views marks them (not passed, stale, the reasons)."""
    final = contracts.delivery_milestone(contract)
    for v in views:
        why = (found or {}).get(v['id'])
        if not why or v.get('state') != 'passed' or v.get('stale'): continue
        v.update(state='pending', stale=True, stale_reasons=list(why), checks_to_rerun=[v['id']], evidence_status='stale',
                 evidence_reason='; '.join(why), repairs_left=max(0, v['max_repairs'] - v['failures']) if isinstance(v.get('max_repairs'), int) else None)
        if v['id'] != final: v['order_note'] = ORDER_NOTE
    return views


def _inputs_unsupported(state, contract):
    """Declared inputs need a plain root. A workflow root judges the whole artifact (handoff, test integrity): refused, not quietly reduced."""
    if not any(contracts.verifier_inputs(m) for m in contract['milestones']): return None
    if namespaces.has_capability(state, 'sequential-engine') or state.get('workflow_version'):
        return 'Declared verifier inputs are not supported on a workflow root: its handoff and test integrity judge the whole artifact.'
    return None


def _inherited(ledger, state, revision, milestone, contract):
    """The latest verdict of this milestone on an EARLIER revision when it is a pass, the milestone is the same in that revision (_signature: title,
    verifier, covers and the text of every output it covers) and the independence rule still holds for THIS revision, else None. It is a way of
    reading the ledger: nothing is written."""
    earlier = [v for v in state['verdicts'] if v['milestone'] == milestone['id'] and v['revision'] < revision]
    if not earlier or earlier[-1]['result'] != 'pass': return None
    try:
        old = load(ledger, state, earlier[-1]['revision'])[0]
    except LedgerError:
        return None
    before = next((m for m in old['milestones'] if m['id'] == milestone['id']), None)
    if before is None or _signature(before, old) != _signature(milestone, contract): return None
    if milestone['verifier']['type'] == 'reviewer':       # the authors of the new revision may be the reviewer: a pass is not carried to someone who would be reviewing their own text
        from .verifiers import reviewer
        try:
            reviewer.check_independence(state['revisions'][revision], milestone['verifier']['config'])
        except LedgerError:
            return None
    return earlier[-1]


def chain_floor(state, revision):
    """The owner-approved revision a recorded one chains from, else itself."""
    return next((r['owner_revision'] for r in state.get('recorded', ()) if r['revision'] == revision), revision)


def _carried_failures(state, revision):
    """Earlier failures of a recorded chain: a record gives no repair round back."""
    floor = chain_floor(state, revision)
    return [v for v in state['verdicts'] if floor <= v['revision'] < revision and v['result'] != 'pass' and v.get('charged', True)]


def _uncharged(state, revision, milestone_id):
    """DUYETMUC47C: the verdicts that used up no repair round stay in sight, each with its reason, past a later approval of the owner too."""
    why = [v.get('uncharged') or '?' for v in state['verdicts']
           if v['revision'] <= revision and v['milestone'] == milestone_id and not v.get('charged', True)]
    return {'uncharged': why} if why else {}


def milestone_views(contract, state, revision, ledger=None, artifact=None, conn=None, *, recorded_environment=False):
    """A milestone is passed only while its LATEST verdict on this revision is a pass; a later failure reopens it.

    With a `ledger` (its project is a Git repository) or an explicit `artifact`, the views also say whether that verdict still speaks for the
    artifact being judged (`artifact`, else the project's artifact now): a pass on another artifact is not passed (`stale`), unless the two
    differ only in the paths the contract itself declares in scope.neutral (there is no built-in list) and the verifier is a command (`neutral_diff`). A
    milestone with no verdict on this revision inherits the latest pass of an earlier revision when its title, verifier, covers and the text of every output it
    covers are the same, the independence rule holds for this revision and that verdict covers the artifact (`carried_from`).
    Without either, the views are what they always were."""
    current = [artifact, artifact is not None]
    neutral = contracts.neutral_globs(contract)
    approved = state['approved']
    carries = (ledger is not None and bool(approved) and approved['revision'] == revision          # nothing is inherited by a revision the owner has not approved
               and approved['sha'] == state['revisions'].get(revision, {}).get('sha'))

    def now():
        if not current[1]:
            current[1] = True
            from .verifiers import artifact as identities
            try:
                current[0] = identities.identity(ledger.project) if ledger is not None and getattr(ledger, 'project', None) else None
            except (LedgerError, OSError, subprocess.SubprocessError):
                current[0] = None
        return current[0]
    views = []
    final = contracts.delivery_milestone(contract)
    for m in contract['milestones']:
        delivery = m['id'] == final
        mine = [v for v in state['verdicts'] if v['revision'] == revision and v['milestone'] == m['id']]
        failures = len([v for v in mine if v['result'] != 'pass' and v.get('charged', True)]) + len([v for v in _carried_failures(state, revision) if v['milestone'] == m['id']])
        passed =bool(mine) and mine[-1]['result'] == 'pass'
        stopped = revision in state['stopped'] and state['stopped'][revision]['milestone'] == m['id']
        verdict, extra = (mine[-1] if mine else None), {}
        if passed and m['verifier']['type'] != 'owner-manual' and state.get('status') not in ('accepted', 'closed'):
            from . import policy_epoch       # dev22 (A-lite, owner 10/11): every view, the cheap ones too; an accepted plan keeps its history
            if not policy_epoch.fresh(state.get('issued_at', {}).get(mine[-1]['receipt'], mine[-1].get('seq')), state.get('policy_epoch')):
                passed = False
                extra.update(stale=True, needs_recheck=True, recheck_note=policy_epoch.NOTE, stale_reasons=[policy_epoch.REASON], checks_to_rerun=[m['id']])
        if ledger is not None or artifact is not None:
            candidate = mine[-1] if passed else (_inherited(ledger, state, revision, m, contract) if not mine and carries and not delivery else None)
            if candidate is not None and ledger is not None and m['verifier']['type'] != 'owner-manual':
                issue = _receipt_origin(ledger, state, m, candidate)
                if issue:
                    passed, candidate = False, None
                    extra.update(stale=True, evidence_status=issue[0], stale_reasons=[issue[1]])
            if candidate is not None and not delivery and contracts.verifier_inputs(m):
                if ledger is not None and getattr(ledger, 'project', None):      # no project to look at (a reader of the ledger alone): as any verdict there, not judged
                    how, why = _covers_inputs(ledger, m, candidate, artifact, keep_history=state.get('status') in ('accepted', 'closed'))
                    if how is None:
                        if passed: passed = False
                        extra.update(stale=True, stale_reasons=why, checks_to_rerun=[m['id']])
                    else:
                        extra['reuse_note'] = 'Giữ từ lần kiểm trước vì các tệp liên quan không đổi.'
                        if not passed: passed, verdict = True, candidate
                        if candidate['revision'] != revision: extra['carried_from'] = candidate['revision']
                elif artifact is not None:
                    if passed: passed = False
                    extra.update(stale=True, stale_reasons=['no project to judge the inputs in'])
            elif candidate is not None and delivery and now() is None:
                passed = False
                extra.update(stale=True, stale_reasons=['chưa xác minh được toàn cây của mốc giao cuối'])
            elif candidate is not None and now() is not None:
                from .verifiers import artifact as identities
                if m['verifier']['type'] == 'owner-manual' and ledger is not None and not identities.is_git(ledger.project):
                    how = 'same'        # without Git the owner's artifact is an opaque document hash; a snapshot identity cannot contradict it
                else:
                    how = covers(ledger, candidate['artifact_sha'], now(), m['verifier']['type'], () if delivery else neutral)
                if ledger is not None and m['verifier']['type'] != 'owner-manual':
                    from . import policy_epoch, verification_evidence
                    made = state.get('issued_at', {}).get(candidate['receipt'], candidate.get('seq'))
                    if not policy_epoch.fresh(made, state.get('policy_epoch')):      # dev22 (A-lite, owner 10/11): before the epoch -> check again
                        how = None
                        extra.update(stale=True, needs_recheck=True, recheck_note=policy_epoch.NOTE, stale_reasons=[policy_epoch.REASON],
                                     checks_to_rerun=[m['id']])
                    binding = verification_evidence.receipt_assessment(ledger, contract, m, revision,
                        candidate['receipt'], now(), task_id=state['task_id'], conn=conn,
                        require_bound=namespaces.has_capability(state, 'sequential-engine'), recorded_environment=recorded_environment)
                    if (how is not None and m['verifier']['type'] == 'command' and state.get('status') not in ('accepted', 'closed')
                            and getattr(ledger, 'project', None)):
                        why = _program_reasons(ledger, m, candidate)          # review of dev24c (P1): every command pass, with or without inputs
                        if why:
                            how = None
                            extra.update(stale=True, stale_reasons=why, checks_to_rerun=[m['id']])
                    if binding is not None and not extra.get('needs_recheck'):
                        if binding.get('environment_changed'):
                            extra.update(execution_environment_changed=True,
                                         environment_note='Verdict ghi trong môi trường khác: nghiệm thu vẫn dựa trên nó; một lần verdict run mới ở đây sẽ chạy lại verifier.')
                        if not binding['reusable'] or (binding['requires_record'] and not binding['recorded']):
                            how = None
                            extra.update(stale=True, stale_reasons=binding['reasons'] or ['Evidence reuse basis must be recorded.'],
                                         checks_to_rerun=binding['checks_to_rerun'], reuse_basis=binding.get('reuse_basis'))
                if how is None:
                    if passed: passed = False; extra['stale'] = True
                else:
                    if not passed: passed, verdict = True, candidate
                    if candidate['revision'] != revision or how == 'neutral': extra['carried_from'] = candidate['revision']
                    if how == 'neutral': extra['neutral_diff'] = True
        if extra.get('stale') and not delivery and m['verifier']['type'] != 'owner-manual':
            extra['order_note'] = ORDER_NOTE
        if m['verifier']['type'] != 'owner-manual':
            if extra.get('stale'):
                extra.setdefault('evidence_status', 'stale')
                reasons = extra.get('stale_reasons') or ['Artifact không còn khớp lần kiểm.']
                extra['evidence_reason'] = '; '.join(reasons)
            elif not verdict:
                extra.update(evidence_status='missing', evidence_reason='Chưa có biên nhận của mốc.')
            elif ledger is None and passed:
                extra.update(evidence_status='unknown', evidence_reason='Chưa đối chiếu bằng chứng với dự án.')
            elif passed and (extra.get('reuse_note') or extra.get('neutral_diff') or extra.get('carried_from')):
                extra.update(evidence_status='reused', evidence_reason=extra.get('reuse_note') or 'Bằng chứng trước còn khớp phạm vi được duyệt.')
            elif passed:
                extra.update(evidence_status='current', evidence_reason='Biên nhận đạt khớp bản đang kiểm.')
            else:
                extra.update(evidence_status='failed', evidence_reason='Lần kiểm gần nhất chưa đạt.')
        views.append({'id': m['id'], 'title': m['title'], 'mode': m['mode'], 'verifier': m['verifier']['type'],
                      'max_repairs': m['max_repairs'], 'state': 'passed' if passed else 'stopped' if stopped else 'failed' if mine and mine[-1]['result'] != 'pass' else 'pending',
                      'runs': len(mine), 'failures': failures, 'repairs_left': max(0, m['max_repairs'] - failures) if not passed else None,
                      **_uncharged(state, revision, m['id']),
                      'last_verdict': ({k: verdict.get(k) for k in ('result', 'by', 'artifact_sha', 'receipt', 'cwd')} if verdict else None), **extra})
    return views


def _accepted_views(contract, state, revision, accepted):
    """The views of an ACCEPTED revision, from what the `plan.accepted` event recorded and not from today's rules: each milestone is passed on the verdict
    that was recorded last with the receipt the event names (`receipts`; the same evidence file can be judged twice, and the second verdict is the one
    accepted). Nothing says `carried_from`, `neutral_diff` or `stale`: the plan was accepted, those are words for a plan still on its way, and what carried
    a pass is in the event (`carried`). A plan accepted under older rules (2.1, the dev2 default neutral list) therefore reads as it was accepted, and its
    report does not move; the one difference is a milestone accepted on a verdict carried from an earlier revision, which the old report called "no verdict
    yet" and which now reads as the pass it was accepted on. `runs`, `failures` and the rest are what the revision recorded."""
    views = milestone_views(contract, state, revision)
    receipts = accepted.get('receipts') or {}
    for view in views:
        wanted = receipts.get(view['id'])
        matching = [v for v in state['verdicts'] if v['milestone'] == view['id'] and wanted and v.get('receipt') == wanted]
        if not matching: continue             # nothing recorded for it: the view stays what the revision itself recorded
        view.update(evidence_status='accepted', evidence_reason='Biên nhận đã được chủ nghiệm thu.')
        view.update(state='passed', repairs_left=None, last_verdict={k: matching[-1].get(k) for k in ('result', 'by', 'artifact_sha', 'receipt', 'cwd')})
    return views


def views_for(ledger, contract, state, revision):
    """The milestone views of `revision` as `plan show`, `plan report` and the hooks read them (accept judges with milestone_views at the artifact it is
    given): carried verdicts included, a pass the artifact has left stale. A revision that was accepted is read from the acceptance record
    (_accepted_views), so what was accepted reads the same forever; any other is read at the project's artifact now."""
    accepted = state['accepted'] if state['accepted'] and state['accepted']['revision'] == revision else None
    if accepted and isinstance(accepted.get('receipts'), dict): return _accepted_views(contract, state, revision, accepted)
    return milestone_views(contract, state, revision, ledger, artifact=accepted['artifact_sha'] if accepted else None, recorded_environment=True)


def resolve(ledger, state):
    """The revision a verdict is about, or None when nothing is approved to run.

    Normally that is the latest revision, once it is approved. While a newer revision is only proposed (an amendment waiting for the
    owner), a milestone whose title and verifier are the same in both may still run on the APPROVED revision: `frozen` says which
    milestones changed (blocked until the new revision is approved) and which did not. Invariant 1: the revision a verdict runs on has a
    plan.approved event, or a plan.amend_recorded one naming the owner's approval; its sha matches its file."""
    if state['status'] == 'approved': return {'revision': state['latest'], 'frozen': None}
    approved, latest = state['approved'], state['latest']
    if (state['status'] != 'proposed' or not approved or approved['revision'] >= latest or state['accepted']
            or approved['revision'] in state['stopped']
            or state['revisions'].get(approved['revision'], {}).get('sha') != approved['sha']):
        return None
    old, _ = load(ledger, state, approved['revision'])
    new, _ = load(ledger, state, latest)
    now = {m['id']: m for m in new['milestones']}
    same = [m['id'] for m in old['milestones'] if m['id'] in now and (m['title'], m['verifier']) == (now[m['id']]['title'], now[m['id']]['verifier'])]
    changed = [m['id'] for m in old['milestones'] if m['id'] not in same]
    ran = ({'approved_revision': approved['based_on_owner_revision'], 'recorded_revision': approved['revision']} if approved.get('recorded')
           else {'approved_revision': approved['revision']})
    return {'revision': approved['revision'], 'frozen': {**ran, 'pending_revision': latest, 'frozen': changed, 'runnable': same}}


def anchor_events(ledger, conn, name):
    state = derive(ledger, conn, name)
    if state is None: raise LedgerError(f'No plan named {name}. Create one with: plan propose.')
    return state


# ---- judge outside the write lock (KHOASO46) ----
# Judging hashes the tree for seconds, so no transaction is open meanwhile. The lock never held the working tree: it may move, as before.

JUDGE_ATTEMPTS = 3
# Events a judgement reads besides what derive() does: the workflow handoff of an engine root and the recorded evidence reuse.
_JUDGED_EVENTS = "kind LIKE 'node.%' OR kind LIKE 'workflow.%' OR kind IN ('plan.revised', 'evidence.reuse')"


def mark_epoch(ledger, name):
    """dev22 (A-lite): the first write under this checkout policy marks the plan's epoch, in its own short write, before anything is judged."""
    from . import policy_epoch
    with ledger.transaction(write=True) as conn:
        state = anchor_events(ledger, conn, name)
        if state['status'] not in ('accepted', 'closed'):
            policy_epoch.ensure(ledger, state['task_id'], conn)


def _judged_state(ledger, conn, name):
    state = anchor_events(ledger, conn, name)
    last = conn.execute(f'SELECT MAX(seq) FROM events WHERE task_id=? AND ({_JUDGED_EVENTS})', (state['task_id'],)).fetchone()[0]
    return state, last


def judged_write(ledger, name, what, judge, write):
    """judge(state) with no transaction open, then write(conn, state, judged) in a write transaction, only on the very plan judged; else
    judged again, at most JUDGE_ATTEMPTS times, then refused. `write` makes every refusal that depends on the state."""
    for _ in range(JUDGE_ATTEMPTS):
        with ledger.transaction() as conn:
            seen = _judged_state(ledger, conn, name)
        judged = judge(seen[0])
        with ledger.transaction(write=True) as conn:
            now = _judged_state(ledger, conn, name)
            if now == seen: return write(conn, now[0], judged)
    raise LedgerError(f'{what} refused: plan {name} changed while it was being judged, {JUDGE_ATTEMPTS} times in a row; nothing was recorded. '
                      'Run the command again when the plan is quiet.')


# ---- commands --------------------------------------------------------------------------------------------------------

import re as _re

# W12a: a plan name becomes part of a filesystem path (plans/<name>/) and of the anchor key (plan:<name>). A name with a path
# separator, a parent ref, a drive form or a leading separator could write OUTSIDE the state root, and a ':' collides with the
# anchor-key separator. Reject all of those BEFORE any write, on every create path. The stored path does not change (W12b/R04 adds
# per-project namespacing); this is only the name gate.
_PLAN_NAME = _re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$')
_FORBIDDEN = {':': "a colon (it is the anchor-key separator plan:<name>)", '/': 'a path separator', chr(92): 'a path separator',
              '..': 'a parent-directory reference'}
_DEVICE = _re.compile(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?', _re.I)     # the rule authority._scope_path applies to path parts


def valid_plan_name(name):
    """Return `name` if it is a safe plan name; else raise LedgerError naming the forbidden character. Rejects ':', '/', '\\', '..',
    a drive form (C:x), and absolute paths — anything that could put the plan file outside plans/<name>/ or break the anchor key."""
    if not isinstance(name, str) or not name:
        raise LedgerError('plan name: expected a non-empty name of letters, digits, _, . or -.')
    for bad, why in _FORBIDDEN.items():
        if bad in name:
            raise LedgerError(f'plan name {name!r} is refused: it contains {why}. A plan name is letters, digits, _, . or - only, '
                              f'so it cannot escape plans/<name>/ or collide with the anchor key.')
    if _re.match(r'^[A-Za-z]:', name):                       # drive form C:x / C:\x
        raise LedgerError(f'plan name {name!r} is refused: it looks like a drive path. A plan name is letters, digits, _, . or - only.')
    from pathlib import PurePath, PureWindowsPath
    if PurePath(name).is_absolute() or PureWindowsPath(name).is_absolute() or name.startswith(('/', chr(92))):
        raise LedgerError(f'plan name {name!r} is refused: it is an absolute or rooted path.')
    if name.endswith(('.', ' ')):                            # Windows drops it: 'x.' would land in plans/<pid>/x (audit W12a c)
        raise LedgerError(f'plan name {name!r} is refused: it ends with a dot or a space, which Windows drops from a path.')
    if _DEVICE.fullmatch(name):                              # 'NUL' would write the anchor, then fail to create plans/<pid>/NUL/
        raise LedgerError(f'plan name {name!r} is refused: it is a reserved Windows device name (CON, PRN, AUX, NUL, COM1-9, LPT1-9).')
    if not _PLAN_NAME.match(name):
        raise LedgerError(f'plan name {name!r} is refused: use 1-100 chars of letters, digits, _, . or - (starting with a letter or digit).')
    return name


def valid_plan_key(request_key):
    """A request key that names a plan anchor (plan:<name> / plan-ns:<name>) carries a plan name: the same check, before any write.
    Other keys keep the v1 key rule only (they may contain ':' without naming a plan)."""
    for prefix in (namespaces.NAMESPACED, ANCHOR):
        if isinstance(request_key, str) and request_key.startswith(prefix):
            valid_plan_name(request_key[len(prefix):])
    return request_key


# W12a -> W12b: the R00 cross-project refusal (`refuse_duplicate_name`) was superseded at R04 by per-project namespaces (`plan-ns:`,
# plans/<project_id>/<name>; see wfkit/namespace-lineage.json and tests/test_wf_namespace.py): two projects may use one plan name without
# sharing a path. The R00 behaviour stays executable at the lineage's old commit; the current code keeps only the name validation above.


def _anchor(ledger, name, title, then=None):
    from ..task_intake import submit
    return submit(ledger, f'Plan {name}: {title}'[:2000], namespaces.NAMESPACED + name, mode='audit', _then=then)['id']


def refuse_form(ledger, raw, author, verb='Propose', fix=None):
    """dev11 (dogfood 05/11): the form refusals of `plan lint` (step 0 FORM_CODES: target, evidence, origin, item sources, decisions; and an
    argv control character) are raised at propose, in approve's ' - [code] text' lines, so a contract approve would refuse is never written.
    The same functions lint calls; the approval-only rules (open unknowns, options, preconditions, confidence) stay with approve, and the
    author/criteria notes stay lint's."""
    from . import lint
    # AUTOLINT: this only SELECTS from the output of lint.lint to refuse propose/amend/reuse; it adds nothing to that output. Each auto_ code here
    # comes from the one auto_block.lint_reasons call at lint.py:87.
    reasons = [r for r in lint.lint(lint.ReadOnlyLedger(ledger.project, ledger.state_root), raw, author)
               if r[0] in lint.FORM_CODES or r[0] in ('argv_control_char', 'criterion_no_fail_clause') or r[0] in lint.OWNER_CODES
               or r[0].startswith(('execution_', 'auto_'))]   # dev11/12; BONOI: what an adapter did not declare; AUTOLINT: a plan unfit to run unseen
    if reasons:
        raise LedgerError(f'{verb} refused: plan lint reports {len(reasons)} form reason{"s" if len(reasons) != 1 else ""} that approve would refuse; '
                          f'nothing was written. {fix[0].upper() + fix[1:] if fix else "Fix them and " + verb.lower() + " again"}:\n' + '\n'.join(f' - [{code}] {text}' for code, text in reasons))
    from . import delegation
    if delegation.required(ledger.state_root):                        # LEADVAI0 (D2): a warning of lint, refused only behind the owner's switch
        for code, text in lint.lead_warnings(contracts.validate(raw)):
            raise LedgerError(f'{verb} refused: the switch plans/lead-subagent.json is on; nothing was written. '
                              f'{fix[0].upper() + fix[1:] if fix else "Name a role and " + verb.lower() + " again"}:\n - [{code}] {text}')
    from . import dientap
    if verb == 'Propose' and dientap.blocking(ledger.state_root):    # DIENTAP (D2): a new contract only; amend and reuse of an open plan only warn
        found = dientap.warnings(contracts.validate(raw))
        if found:
            raise LedgerError('Propose refused: the switch plans/dien-tap.json is on and the contract does not declare and rehearse the steps the '
                              'owner runs; nothing was written. Add the rehearsal block and propose again:'
                              + ''.join(f'\n - [{code}] {text}' for code, text in found))


AMEND_FIX = 'the existing plan was not reused; plan amend writes a new revision with the fix (the four sentences of the owner part), then approve it'


def refuse_owner_part(ledger, contract, verb='Propose', fix=None):
    """dev12 (review K3), dev14 (review L2, L3): every caller, the library included, is refused a revision that breaks a contract rule approve
    applies (step0.contract_rules: the owner part and a reviewer criterion's "fail if"), before anything is written; propose --reuse-existing the
    same. The propose and amend commands run the whole refuse_form instead."""
    from . import step0
    reasons = step0.contract_rules(ledger, contract)
    if reasons:
        raise LedgerError(f'{verb} refused: the contract breaks {len(reasons)} rule{"s" if len(reasons) != 1 else ""} approve applies; nothing was written. '
                          f'{fix[0].upper() + fix[1:] if fix else "Fix it and " + verb.lower() + " again"}:' + ''.join(f'\n - [{c}] {t}' for c, t in reasons))


def with_warnings(shown, contract, ledger=None):
    """dev14 (owner "Đồng ý"): the result of propose / amend / approve carries the owner-part warnings (words that may be technical); never a refusal.
    DIENTAP: with the ledger (propose, amend), the rehearsal warnings too, as '[code] text' lines, when the ledger has an owner-rules file."""
    from . import lint
    warnings = lint.owner_view_warnings(contract) + lint.lead_warnings(contract)
    if warnings and isinstance(shown, dict): shown = dict(shown, warnings=[list(w) for w in warnings])
    found = lint.rehearsal_warnings(ledger, contract) if ledger is not None else []
    if found and isinstance(shown, dict): shown = dict(shown, rehearsal_warnings=[f'[{code}] {text}' for code, text in found])
    return shown


DEFAULT_OWNER_GATE = {'amendments': 'record-minor', 'acceptance': 'visible'}


def with_default_gate(raw, before=None, approved=False):
    """BOTHOI46 (B): a contract written by the `plan propose` / `plan amend` command with no owner_gate gets the default one, record-minor amendments and
    visible acceptance, so a small amendment is recorded instead of waiting for the owner. Nothing is added when the author declared an owner_gate (any value),
    when the contract has an `auto` block (a record-minor contract may not run unseen), or when the contract does not meet the form visible acceptance needs
    (an owner-manual milestone and exactly one question): then it stays as written and lint keeps its note. The result is what is validated, hashed and written.
    `before` (amend) is the contract of the owner-approved revision, else of the latest one: its owner_gate is kept, never replaced by the default; a plan
    the owner approved without one stays without one."""
    if not isinstance(raw, dict) or 'owner_gate' in raw or 'auto' in raw: return raw
    gate = (before or {}).get('owner_gate')
    if not gate and approved: return raw
    trial = dict(raw, owner_gate=dict(gate or DEFAULT_OWNER_GATE))
    try:
        contract = contracts.validate(trial)
    except LedgerError:
        return raw
    from . import lint
    return raw if lint.owner_gate_rules(contract) else trial


def propose(ledger, name, raw, author, workflow=False, capabilities=None, reuse_existing=False, check_form=False):
    valid_plan_name(name)                       # W12a: reject ':', path chars, drive form, absolute — before any write
    key_field(name); key_field(ANCHOR + name)
    metadata = namespaces.workflow_metadata(workflow, capabilities)
    text_field(author, 'author', 100); refuse_owner_author(author)
    if check_form: raw = with_default_gate(raw)         # BOTHOI46 (B): the command only; a library caller writes what it passes
    contract = contracts.validate(raw)
    _env_inputs_outside(ledger, contract)                             # dev24b (P2): env_inputs outside the repository
    if reuse_existing:
        # Re-entry only: never amend, upgrade capabilities, approve or revive an
        # old plan. The execution gates still check its current grant/deadline.
        with ledger.transaction() as conn:
            existing = namespaces.resolve(ledger, conn, name)
            if existing:
                state = anchor_events(ledger, conn, existing['request_key'])
                if state['status'] in ('accepted', 'closed', 'stopped_with_report'):
                    raise LedgerError('Cannot reuse a completed or stopped plan; read its report and use a new work name or the authorized recovery path.')
                if state['revisions'][state['latest']]['sha'] != content_hash(contract):
                    raise LedgerError('Existing plan has a different contract; read it and use plan amend if authorized.')
                if {k: state[k] for k in ('workflow_version', 'capabilities') if k in state} != metadata:
                    raise LedgerError('Existing plan has different workflow capabilities; reuse cannot upgrade its grant.')
                reused = state['selector']
            else:
                reused = None
        if reused:
            # dev12 (reviews F4, K2; owner "Sửa tiếp hết"): a plan is reused only if it meets the rules of today, approved or not: the command
            # by lint's form rules, every caller by the contract rules approve applies (owner part, "fail if": dev14 L2). The refusal names the
            # way out: plan amend, then approve the new revision.
            if check_form: refuse_form(ledger, raw, author, verb='Reuse', fix=AMEND_FIX)
            else: refuse_owner_part(ledger, contract, verb='Reuse', fix=AMEND_FIX)
            return with_warnings(_show(ledger, reused), contract, ledger)     # review of dev14 (P3): the warnings of a first propose, again
    selector = namespaces.NAMESPACED + name
    from . import solution_link
    solution_link.prepare(ledger, selector, contract)
    contracts.require_unknown_scope(contract)   # W31a: the write-time rule of a plan-ns revision, checked before anything is written
    # dev11: with check_form (the `plan propose` command), what lint reports as a form refusal and approve would refuse stops here, before any
    # write; after re-entry (judged above, dev12) and after the more specific refusals above. Every other caller is refused the contract rules
    # approve applies (the owner part, "fail if": dev12 K3, dev14 L3); the rest of lint's form rules stay the command's and approve's.
    if check_form: refuse_form(ledger, raw, author)
    else: refuse_owner_part(ledger, contract)
    # The ledger, not a leftover v1.json, says whether the plan exists (rechecked under the write lock).
    with ledger.transaction() as conn:
        found = derive(ledger, conn, selector)
    if found and found['latest']: raise LedgerError(f'Plan {name} already exists; change it with plan amend.')
    sha = content_hash(contract)                # what write_revision records as content_sha

    def first_revision(conn, task_id):
        # One write transaction with the anchor row (task_intake.submit `_then`): a refusal here rolls the anchor back. A file it then
        # leaves is a leftover the next propose renames.
        if derive(ledger, conn, selector)['latest']: raise LedgerError(f'Plan {name} already exists; change it with plan amend.')
        if contracts.write_revision(ledger, selector, 1, contract, conn=conn) != sha:    # before the event: it asks the ledger what exists
            raise LedgerError(f'Plan {name}: the written revision does not hash to the proposed contract.')
        emit(ledger, conn, task_id, 'plan.proposed', {'plan': name, 'revision': 1, 'sha': sha, 'author': author, 'content_author': author, 'title': contract['title'], **metadata})
        from . import policy_epoch
        policy_epoch.ensure(ledger, task_id, conn)                   # review of dev22 (P2): propose is the plan's first write
        solution_link.record(ledger, conn, task_id, selector, 1, sha, contract)

    _anchor(ledger, name, contract['title'], then=first_revision)
    with after_record(f'the proposal of plan {name}'):
        shown = with_warnings(_show(ledger, selector), contract, ledger)
        return _assignment_view(ledger, name, 1, contract, shown)


def _assignment_view(ledger, name, revision, contract, shown):
    """PHANCONG (D1): a revision with an assignment block gets its view folder outside the repository, written from the sealed contract; the
    result names it. Without the block nothing is written and the result is as before, except that a kept template of this repository is offered."""
    from . import assignment
    block = contract.get('assignment')
    if block:
        folder = assignment.write_view(ledger.state_root, ledger.project_id, name, revision, block)
        return dict(shown, assignment_view={'folder': str(folder), 'summary': assignment.summary_line(block)}) if isinstance(shown, dict) else shown
    offered = assignment.offered_template(ledger.state_root, ledger.project_id)
    if offered and isinstance(shown, dict):
        return dict(shown, assignment_template={'file': str(assignment.template_path(ledger.state_root, ledger.project_id)),
                                                'summary': assignment.summary_line(offered)})
    return shown


def check_assignment_view(ledger, name, revision):
    """PHANCONG (D1): before anything else of approve, the view folder of the revision being approved must be the sealed text byte for byte
    (assignment_view_mismatch). A plan without the block, or one that cannot be read here, is left to the checks below as before."""
    try:
        with ledger.transaction() as conn:
            state = anchor_events(ledger, conn, name)
        revision = state['latest'] if revision is None else revision
        contract = load(ledger, state, revision)[0] if revision in state['revisions'] else None
    except LedgerBusy:
        raise                                       # a busy ledger never skips this check
    except (LedgerError, OSError, KeyError, TypeError):
        return
    if contract and contract.get('assignment'):
        from . import assignment
        assignment.check_view(ledger.state_root, ledger.project_id, state['name'], revision, contract['assignment'])


def amend(ledger, name, raw, reason, author, events=None, keep_content_author=False, check_form=False, goal_sources=(), role_review=None):
    """A new revision, never an edit. Approval and verdicts belong to a revision, so an amendment needs a new approval.
    `events(revision)` -> [(kind, payload)] are written in the same transaction (step 0: unknown.closed, poc.answered).
    `content_author` is who wrote the text of the revision (step 0 judges evidence by it, C12): the author, except when closing an unknown only
    changes that unknown (keep_content_author), which leaves the text with whoever wrote it before."""
    text_field(reason, 'reason', 200); text_field(author, 'author', 100); refuse_owner_author(author)
    seen = None                                                    # (latest, owner-approved revision) the gate was read on
    if check_form and isinstance(raw, dict) and 'owner_gate' not in raw:      # BOTHOI46 (B): as propose, keeping the gate the plan already has
        with ledger.transaction() as conn:
            state = anchor_events(ledger, conn, name)
            owner = state.get('owner_approved')
            before = load(ledger, state, owner['revision'] if owner else state['latest'])[0]
            seen = (state['latest'], owner['revision'] if owner else None)
        raw = with_default_gate(raw, before, bool(owner))
    contract = contracts.validate(raw)
    _env_inputs_outside(ledger, contract)                             # dev24b (P2): env_inputs outside the repository
    if check_form: refuse_form(ledger, raw, author, verb='Amend')        # dev11: the plan amend command, as plan propose
    else: refuse_owner_part(ledger, contract, verb='Amend')              # dev12 K3, dev14 L3: the library too (the contract rules of approve)
    with ledger.transaction(write=True) as conn:
        state = anchor_events(ledger, conn, name)
        if state['status'] in ('accepted', 'closed'): raise LedgerError(f'Plan {name} is {state["status"]}; it cannot be amended.')
        if seen is not None and seen != (state['latest'], (state.get('owner_approved') or {}).get('revision')):
            raise LedgerError(f'Plan {name} moved while the amendment was read; nothing was written, run it again.')
        from . import plan_rounds, policy_epoch
        if state.get('owner_approved'):                  # VONGCOVAN: refused before any write, so an answer given late costs the owner nothing
            late = plan_rounds.amend_refusal(state, load(ledger, state, state['owner_approved']['revision'])[0])
            if late: raise LedgerError(late)
        policy_epoch.ensure(ledger, state['task_id'], conn)       # dev22 (A-lite): a write of this OneCrew marks the plan's policy epoch
        latest, sha_now = state['latest'], content_hash(contract)
        if state['revisions'][latest]['sha'] == sha_now: raise LedgerError('The amendment is identical to the current revision.')
        revision = latest + 1
        from . import solution_link, acceptance_diff
        solution_link.validate_revision(ledger, conn, state['selector'], contract)
        # review of dev17 (P1): the card tells the owner what approving changes, so the base is the last APPROVED revision, not the one just
        # before (rev 2 unapproved inserts M0, rev 3 only retitles: rev 3 is still a change of acceptance from rev 1). No approval yet: the latest.
        # BAMTHAT: the OWNER's approval, so a chain of records is judged as one change
        base = state['owner_approved']['revision'] if state.get('owner_approved') else latest
        previous_contract = load(ledger, state, base)[0]
        from . import goal_history
        if len(set(goal_sources)) != len(goal_sources):
            raise LedgerError('Each goal source may be cited once.')
        sources = [goal_history.source(conn, state, seq) for seq in goal_sources]
        latest_contract = previous_contract if base == latest else load(ledger, state, latest)[0]
        stale = (contract.get('presentation') == latest_contract.get('presentation') and
                 (state['revisions'][latest].get('presentation_stale') or contract['items'] != latest_contract['items']
                  or contract['scope'] != latest_contract['scope']))
        diff = acceptance_diff.classify_contract(previous_contract, contract)        # W05/T21: recorded with the amendment; the owner still approves it
        review = None
        if role_review is not None and state.get('owner_approved'):      # VAICODINH46: a call id; what the reviewer said is read from the ledger
            from . import engine_role
            review = engine_role.read_review(ledger, conn, state, previous_contract, contract, sha_now, role_review)
        written = list(events(revision)) if events else []       # an unknown closed by this very amendment counts for its own gate
        other = sorted({kind for kind, _ in written} - {'unknown.closed', 'poc.answered', 'survey.finished', 'survey.denied'})      # step 0
        if other: raise LedgerError(f'An amendment writes only the rows of closing an unknown (step 0), not {", ".join(other)}.')
        closing = {p['unknown']: p for kind, p in written if kind == 'unknown.closed'}
        judged = dict(state, closed_unknowns={**state['closed_unknowns'], **closing})
        gate_view = _amend_gate(ledger, judged, previous_contract, contract, review)
        sha = contracts.write_revision(ledger, state['selector'], revision, contract, conn=conn)
        from . import goal_exchange
        pins = (goal_exchange.pin(ledger, contract)
                if goal_exchange.applies(contract) and state['selector'].startswith(namespaces.NAMESPACED) else None)
        if pins is not None and gate_view and gate_view['gate'] == 'record' and not gate_view.get('roles'):      # a file may have moved since: judge what is pinned
            decision, _, pins, _ = goal_exchange.evaluate(ledger, judged, previous_contract, contract)
            if decision['gate'] != 'record':
                gate_view = dict(gate_view, gate='approve', kinds=[], text='The owner has to approve this revision. A check file moved while it was judged.')
        if pins is not None and gate_view and gate_view.get('roles'):      # a change of roles alone reads no check file: compare them here
            if goal_exchange.unread(state, pins, previous_contract, contract):
                gate_view = dict({k: v for k, v in gate_view.items() if k != 'roles'}, gate='approve', kinds=[],
                                 text='The owner has to approve this revision. A check file differs from the copy that was read, or there is no copy.')
        emit(ledger, conn, state['task_id'], 'plan.amended', {'plan': state['name'], 'revision': revision, 'from_revision': latest, 'sha': sha,
                                                               'parent_sha': state['revisions'][latest]['sha'], 'reason': reason,
                                                               'goal_sources': sources, 'presentation_stale': bool(stale),
                                                               'acceptance_diff': {'classification': diff['classification'], 'summary': diff['summary'], 'compared_with': base,
                                                                                   'changes': [{k: c[k] for k in ('path', 'kind', 'acceptance')} for c in diff['changes'][:20]]},
                                                               'author': author, 'title': contract['title'], **({'role_review': review, 'role_review_call': review['call']} if review else {}),
                                                               'content_author': (state['revisions'][latest].get('content_author') or state['revisions'][latest].get('author')) if keep_content_author else author,
                                                               **({'gate': {k: gate_view[k] for k in ('gate', 'kinds', 'categories', 'behind', 'fixable', 'uncompared') if k in gate_view}}
                                                                  if gate_view else {})})
        for kind, payload in written: emit(ledger, conn, state['task_id'], kind, payload)
        if pins is not None: emit(ledger, conn, state['task_id'], PINS_KIND, {'plan': state['name'], 'revision': revision, 'files': pins})
        solution_link.record(ledger, conn, state['task_id'], state['selector'], revision, sha, contract)
        if gate_view and gate_view['gate'] == 'record':      # never plan.approved
            owner = state['owner_approved']
            emit(ledger, conn, state['task_id'], RECORD_KIND, {'plan': state['name'], 'revision': revision, 'sha': sha, 'owner_revision': owner['revision'],
                                                                'owner_approval_seq': state['owner_approval_seq'], 'kinds': gate_view['kinds'],
                                                                'reasons': [], 'by': 'machine', **(goal_exchange.interposed(state) if pins is not None else {}),
                                                                **{k: gate_view[k] for k in ('tier', 'paths', 'confirmed_by', 'changed') if k in gate_view},
                                                                **({'roles': gate_view['roles'], 'role_review': review} if gate_view.get('roles') else {})})
    from . import active_plan; active_plan.export(ledger, name)  # L2: one line (hooks read the exported file, not the ledger)
    with after_record(f'revision {revision} of plan {state["name"]}'):
        shown = _show(ledger, name)
        if gate_view: shown = dict(shown, amend_gate=gate_view)
        return _assignment_view(ledger, state['name'], revision, contract, with_warnings(shown, contract, ledger))


CATEGORY_ORDER = ('pham-vi', 'quyen', 'chi-phi', 'phuong-an')


def _amend_gate(ledger, state, approved_contract, contract, role_review=None):
    """Record or wait? None when neither contract has owner_gate: as before."""
    owner = state.get('owner_approved')
    old_gate = (approved_contract.get('owner_gate') or {}) if owner else {}
    new_gate = contract.get('owner_gate') or {}
    if not old_gate and not new_gate: return None
    from . import amend_gate, step0
    used = sum(1 for r in state['recorded'] if {'them-vai', 'doi-model'} & set(r.get('kinds') or ()))      # VAICODINH46: counted per plan
    judged = amend_gate.classify(approved_contract, contract, role_review, used) if owner else {'gate': 'approve', 'kinds': [], 'reasons': []}
    blocked = []
    if not owner or state['revisions'].get(owner['revision'], {}).get('sha') != owner.get('sha'): blocked.append('no revision of this plan is approved by the owner')
    from . import goal_exchange
    same_goal = bool(owner) and goal_exchange.applies(approved_contract) and goal_exchange.applies(contract)
    if not same_goal and (old_gate.get('amendments') != 'record-minor' or new_gate.get('amendments') != 'record-minor'):
        blocked.append('the owner-approved contract and the new one do not both say owner_gate.amendments = record-minor')
    if not state['selector'].startswith(namespaces.NAMESPACED): blocked.append('an old plan: anchor')
    if state.get('workflow_version') is not None or state.get('capabilities'): blocked.append('a workflow (engine) root')
    if (state['status'] in ('stopped_with_report', 'accepted', 'closed') or state['accepted'] or state.get('closed')
            or any(owner is None or r >= owner['revision'] for r in state['stopped'])):
        blocked.append('the plan was stopped, accepted or closed')
    # a waiting revision is never replaced by a record
    behind = state['latest'] if owner and state['latest'] != (state['approved'] or {}).get('revision') else None
    # DUYETMUC47: a revision that is still being discussed is not the owner's yet, so the next one may take its place
    if same_goal and behind and (state['revisions'][behind].get('gate') or {}).get('gate') == 'exchange' and not goal_exchange.to_owner(state):
        behind = None
    if behind: blocked.append(f'revision {behind} still waits for the owner')
    from . import plan_rounds               # VONGCOVAN x DUYETMUC47: a disagreement the owner never chose on is never passed by a machine record
    unsettled = plan_rounds.unchosen(state) if owner else []
    if unsettled: blocked.append('lead and advisor still disagree on ' + ', '.join(unsettled) + ' and you have not chosen')
    new = [c for c in plan_rounds.silent(state, state.get('latest')) if c not in unsettled] if owner else []     # said, not answered yet
    if new: blocked.append('the lead has not answered ' + ', '.join(new) + ' of the advisor')
    blocked +=[f'[{code}] {text}' for code, text in step0.contract_rules(ledger, contract)]
    categories = [c for c in CATEGORY_ORDER if any(r['category'] == c for r in judged['reasons'])]
    # VAICODINH46 stands: a role review the lead asked for decides a change of roles alone (its "no" too); anything beside the roles is the new gate's
    from . import goal_gate
    if same_goal and not (role_review is not None and _roles_alone(approved_contract, contract) and not goal_gate.reviewer_owner(approved_contract, contract)
                          and not goal_gate.vendor_owner(approved_contract, contract)):
        view = goal_exchange.gate(ledger, state, approved_contract, contract, blocked)
        return dict(view, categories=categories) if view['gate'] == 'approve' else view      # why the owner is asked, as before
    record = judged['gate'] == 'record' and not blocked
    return {'gate': 'record' if record else 'approve', 'kinds': judged['kinds'], 'categories': categories, 'reasons': judged['reasons'],
            **({'roles': judged['roles']} if record and judged.get('roles') else {}),
            **({'behind': behind} if behind else {}),
            **({'not_recorded_because': blocked} if blocked else {}),
            'text': (f'Recorded, not approved: the plan runs on under the owner\'s approval of revision {owner["revision"]}; the owner sees it on '
                     'the batch page (plan batch).' if record else 'The owner has to approve this revision.'
                     + (' Categories: ' + ', '.join(categories) + '.' if categories else ''))}


def _roles_alone(before, after):
    """True: the two contracts differ in assignment.roles and in nothing else."""
    rest = lambda c: dict(c, assignment={k: v for k, v in (c.get('assignment') or {}).items() if k != 'roles'})
    return rest(before) == rest(after) and (before.get('assignment') or {}).get('roles') != (after.get('assignment') or {}).get('roles')


def _base_tracked(ledger, walk=True):
    """The tree of the tracked files as the owner approves (HEAD + changes to tracked files, never an untracked file): where a reviewer's diff
    starts, so no untracked content can be on the base side of it. None outside a Git repository."""
    from .verifiers import command
    try:
        with command.snapshot_limits():
            if walk: command.refuse_hard_links(ledger.project)      # its content may be a kept file's: never hashed into a pinned base (review D-R04). Without the walk, tracked_tree still judges each file it reads
            return command.tracked_tree(ledger.project)
    except command.HardLinked:
        raise
    except (LedgerError, OSError, subprocess.SubprocessError):
        return None


def _base_artifact(ledger):
    """The tree the project is in as the owner approves: what a reviewer verifier later diffs against. None outside a Git repository. A working tree that
    holds a hard-linked name (or one reached through a junction) is refused, never approved without a base (command.verified_sha, review D-R02)."""
    from .verifiers import command
    try:
        with command.snapshot_limits():
            return command.verified_sha(ledger.project)
    except command.HardLinked:
        raise
    except (LedgerError, OSError, subprocess.SubprocessError):
        return None


def _refuse_hard_links(ledger):
    """Before step 0 runs: a Git working tree with a hard-linked name, or one reached through a junction, is not approved. Its base trees would hash
    that content (maybe a kept .env), and an approval without them would end every reviewer milestone of the plan (review D-R02). The owner replaces
    the link with a copy and approves again; nothing is recorded until then."""
    from .verifiers import command
    try:
        with command.snapshot_limits():
            command.refuse_hard_links(ledger.project)
    except command.HardLinked:
        raise
    except (LedgerError, OSError, subprocess.SubprocessError):
        pass                                                # not a Git repository, or no commit yet: there is no base tree to make


def _unadvised(state):
    """Every field derive() gave but the advice. None of them moves by itself (clock, event count): a difference is a real change."""
    return {key: value for key, value in state.items() if key not in ('advice', 'advised_all', 'reviews', 'reads')}   # VONGCOVAN: both are advice too


@contextmanager
def _approval_write(ledger, name, revision, first, proposal_check, verdict, judge):
    """KHOASO46 (D5): approve's write transaction, only while nothing but advice differs from `first`, the state step 0 judged. New advice:
    judged again with no transaction open, then compared again. approve already refused a `revision` that is not `first`'s latest."""
    from . import step0
    said = (first['advice'].get(revision), first['advised_all'])      # advised_all: advice repeated word for word is still new
    for attempt in range(JUDGE_ATTEMPTS):
        if attempt: verdict = judge(said[0])
        with ledger.transaction(write=True) as conn:
            state = anchor_events(ledger, conn, name)
            if state['status'] == 'closed': raise LedgerError('The root was closed while step 0 was being checked.')
            if _unadvised(state) != _unadvised(first) or step0.latest_proposal_check(conn, state['task_id'], revision) != proposal_check:
                raise LedgerError('The plan changed while step 0 was being checked (for example the lead answered the advisor); nothing was recorded. '
                                  'Read plan present, then run the same approve command again.')
            now = (state['advice'].get(revision), state['advised_all'])
            if now == said:
                yield conn, state, verdict
                return
            said = now
    raise LedgerError(f'The plan changed while step 0 was being checked: new advice arrived {JUDGE_ATTEMPTS} times in a row; '
                      'nothing was recorded. Run approve again.')


def approve(ledger, name, by, reference, revision=None, tick=(), choose=None, estimate=None, side=()):
    """Owner only, and only when step 0 is done (step0.evaluate): every reason it is not is returned in one refusal. The
    owner's `choose` is recorded here and nowhere else."""
    from . import step0
    check_assignment_view(ledger, name, revision)            # PHANCONG: the text the owner read is the sealed text, before any other check
    require_owner(by, 'Approving a plan'); text_field(reference, 'reference', 500)
    from . import estimates
    if estimate is not None: estimates.normalize(estimate)
    with ledger.transaction() as conn:                       # read first: the preconditions below may run for minutes
        state = anchor_events(ledger, conn, name)
        if state['status'] == 'closed': raise LedgerError('A closed root cannot be reopened by approval; create a new root.')
        revision = state['latest'] if revision is None else revision        # dev12 (review F2): 0 is a revision number, never 'the latest'
        if revision != state['latest']: raise LedgerError(f'Only the latest revision ({state["latest"]}) can be approved.')
        contract, sha = load(ledger, state, revision)
        approved, closed = state['approved'], step0.closed_events(conn, state['task_id'])
        unsupported = _inputs_unsupported(state, contract)
        if unsupported: raise LedgerError(unsupported)
        from . import solution_link
        solution_link.validate_root(ledger, conn, state, contract, sha, revision)
        written_by = state['revisions'][revision].get('content_author') or state['revisions'][revision].get('author')
        advice = state['advice'].get(revision)
        first = state
        proposal_check = step0.latest_proposal_check(conn, state['task_id'], revision)      # W47
    # approving a recorded revision is a real approval, not a repeat
    if approved and not approved.get('recorded') and approved['revision'] == revision and approved['sha'] == sha:   # a repeat is a no-op, but the choice is made once
        if choose is not None and choose != approved.get('chosen'):
            raise LedgerError(f'The choice was made once ({approved.get("chosen")}); changing it needs plan amend (a change request).')
        # dev12 (review K2; owner "Sửa tiếp hết"): a repeat meets the contract rules of today (the owner part, a criterion's "fail if"), so a plan
        # approved before them is never confirmed as approved again; the approval it has stays recorded, and plan amend is the way out.
        today = step0.contract_rules(ledger, contract)
        if today:
            raise LedgerError(f'Approve refused: revision {revision} was approved before the rules of today and does not meet them '
                              f'({len(today)} reason{"s" if len(today) != 1 else ""}); the approval it has stays recorded. Write the fix with plan amend '
                              '(the four sentences of the owner part), then approve the new revision:' +''.join(f'\n - [{c}] {t}' for c, t in today))
        from . import plan_rounds                       # VONGCOVAN: "approved" again would read as a choice made on what is open now
        late = plan_rounds.repeat_refusal(state, revision, side)
        if late: raise LedgerError(late)
        return with_warnings(_show(ledger, name), contract)       # review of dev14 (P3): a repeat shows the warnings too
    from . import plan_rounds
    sides = plan_rounds.check_sides(state, revision, side)    # VONGCOVAN: an open disagreement is never decided by silence
    # Defer the full snapshot to delivery when every command declares its inputs.
    inputs_only = contracts.all_inputs_declared(contract)
    if not inputs_only: _refuse_hard_links(ledger)
    from . import root_writer
    with ledger.transaction() as conn:                       # T26 E4: refused before step 0 runs (repeated at the write below)
        root_writer.check_approval(ledger, conn, state, contract)
    should = {i['id'] for i in contract['items'] if i['tier'] == 'should'}
    ticked = sorted(set(tick))
    if set(ticked) - should: raise LedgerError('Only should items can be ticked: ' + ','.join(sorted(set(ticked) - should)))
    # dev12 (review F1): step 0 judges the owner part too (lint.owner_view), on this contract, for every caller; the write below records only
    # this revision at this sha, so an amendment written while step 0 runs is never approved unchecked.
    def judge(advice): return step0.evaluate(ledger, name, revision, sha, contract, closed, choose, author=written_by, advice=advice, proposal_check=proposal_check)
    verdict = judge(advice)
    base_artifact, base_tracked = (None if inputs_only else _base_artifact(ledger)), _base_tracked(ledger, walk=not inputs_only)
    from . import goal_exchange
    pins = goal_exchange.pin(ledger, contract) if goal_exchange.applies(contract) else None
    with _approval_write(ledger, name, revision, first, proposal_check, verdict, judge) as (conn, state, verdict):
        sides = plan_rounds.check_sides(state, revision, side)     # again: the lead may have answered while step 0 ran
        from . import policy_epoch
        policy_epoch.ensure(ledger, state['task_id'], conn)       # dev22 (A-lite): a write of this OneCrew marks the plan's policy epoch
        root_writer.check_approval(ledger, conn, state, contract)     # a writer that went live meanwhile; nothing is recorded
        late = [r for r in step0.contract_rules(ledger, contract) if r not in verdict['reasons']]
        if late:            # dev12 (review K4): owner rules created while step 0 ran: judged again here, in the write that would record
            verdict = dict(verdict, ok=False, reasons=verdict['reasons'] + late)
        if verdict['results']: step0.record_run(ledger, conn, state['task_id'], name, revision, sha, verdict, 'approve')
        if verdict['ok']:
            solution_link.validate_root(ledger, conn, state, contract, sha, revision)
            from .retention import pin_trees
            bases = [tree for tree in (base_artifact, base_tracked) if tree is not None]
            if bases: pin_trees(ledger, name, *bases)
            emit(ledger, conn, state['task_id'], 'plan.approved', {'plan': name, 'revision': revision, 'sha': sha, 'by': by, 'reference': reference,
                                                                    'ticked': ticked, 'chosen': choose, **({'sides': sides, 'side_words': plan_rounds.chosen_words(state, revision, sides)} if sides else {}),
                                                                    'base_artifact': base_artifact,
                                                                    **({'base_tracked': base_tracked} if base_tracked else {}), **session_info()})
            if pins is not None and state['selector'].startswith(namespaces.NAMESPACED):
                emit(ledger, conn, state['task_id'], PINS_KIND, {'plan': name, 'revision': revision, 'files': pins})
            from ..budget_core import ensure_plan_group
            ensure_plan_group(ledger, conn, state['selector'])
            _supersede_holds(ledger, conn, state, revision)
            estimates.ensure_baseline(ledger, conn, state['selector'], estimate)
            step0.record_closed(ledger, conn, state['task_id'], name, revision, sha, verdict, choose)
    if not verdict['ok']: raise LedgerError(step0.refusal_text(verdict))   # after the commit, so the precondition run stays recorded
    with after_record(f'the approval of plan {name}'):
        from . import active_plan; active_plan.export(ledger, name, take_over=True)  # L2; dev25: the owner's approval makes it the governing plan
        return with_warnings(_show(ledger, name), contract)


def _supersede_holds(ledger, conn, state, revision):
    """A question about holding work under an earlier revision has no answer left once the owner approved a newer one: that approval is the owner's own act, and
    it answers the question's subject. The row says so with its own provenance; it is never written as a choice among the question's options."""
    rows = conn.execute("SELECT id,revision,payload FROM requests WHERE task_id=? AND state='pending'", (state['task_id'],)).fetchall()
    for row in rows:
        action = json.loads(row['payload']).get('action') or {}
        if action.get('type') != 'v2.workflow_hold' or (action.get('parameters') or {}).get('contract_revision') == revision: continue
        stamp = utcnow()
        answer = {'id': 'SUPERSEDED-' + row['id'], 'request_id': row['id'], 'revision': row['revision'], 'choice': 'superseded_by_approval', 'recorded_at': stamp,
                  'provenance': {'actor': None, 'source': 'plan.approved', 'reference': f'revision {revision} approved', 'trust': 'ledger_event', 'by': None, 'decided_by': None},
                  'action_applied': False}
        conn.execute("UPDATE requests SET state='answered',answer=?,updated_at=? WHERE id=? AND state='pending'", (canonical(answer), stamp, row['id']))
        emit(ledger, conn, state['task_id'], 'request.superseded', {'plan': state['name'], 'revision': revision, 'request_id': row['id'], 'request_revision': row['revision'],
                                                                    'by_approval': True, 'grants_authority': False})


def _as_tree(ledger, value):
    """What `--artifact-sha` names, as a tree hash. Only a 40/64-hex id is ever given to git (anything else, an option such as --relative=docs
    included, is refused here, before git runs); a commit id is read as its tree. A hex id git cannot resolve is returned as it is, so it still
    fails the comparison with the verdicts' artifacts."""
    from .verifiers import command
    if not isinstance(value, str) or not command.TREE_ID.fullmatch(value):
        raise LedgerError('--artifact-sha must be a tree (or commit) id of 40 or 64 lowercase hex characters, not ' + repr(str(value)[:40]) + '.')
    if set(value) == {'0'}:
        raise LedgerError('--artifact-sha is the null id (all zeros): that is what a receipt records when no artifact could be made, never an artifact to accept.')
    try:
        tree = command._git(ledger.project, 'rev-parse', '--verify', '-q', '--end-of-options', value + '^{tree}')
    except (LedgerError, OSError, subprocess.SubprocessError):
        return value
    return tree if command.TREE_ID.fullmatch(tree or '') else value


def _refuse_undelegated(ledger, conn, task_id, contract):
    """LEADVAI0 (D4, D9): with the owner's switch on, a plan with edits is not accepted while its rows (all revisions) show work and no delegation,
    or a patch of an outside engine that no Claude role has judged. ok, no_work and blind pass."""
    from . import delegation
    if not delegation.has_edits(contract) or not delegation.required(ledger.state_root): return
    rows = conn.execute('SELECT kind, payload FROM events WHERE task_id=? AND kind IN (?,?,?,?) ORDER BY seq', (task_id, *delegation.KINDS))
    found = delegation.evidence((r['kind'], json.loads(r['payload'])) for r in rows)
    if found['state'] == 'none':
        raise LedgerError(f'Cannot accept: this plan records {found["work_rows"]} file edit(s), {found["sandbox_runs"]} sandbox run(s) and 0 role '
                          'delegations (plans/lead-subagent.json is on). Give the work to one role (Agent or Task) and accept again, or the owner '
                          'turns the switch off. Nothing was written.')
    if found['state'] == 'unreviewed':
        named = ', '.join(sha[:12] for sha, verdict in found['patches'].items() if verdict is None)
        raise LedgerError(f'Cannot accept: engine patch {named} is not reviewed (plans/lead-subagent.json is on). A Claude role reviews it and '
                          'answers with the line "SOAT <those 12 characters> DAT" or "... KHONG", then accept again; or the owner turns the switch '
                          'off. Nothing was written.')


def accept(ledger, name, by, reference, artifact_sha, *, expected_revision=None):
    """The owner's acceptance. Refused unless every milestone of the current revision has a passing verdict and the final one
    was observed on exactly the artifact being accepted (invariants 4 and 6)."""
    require_owner(by, 'Accepting the result'); text_field(reference, 'reference', 500)
    artifact_sha = _as_tree(ledger, artifact_sha)
    mark_epoch(ledger, name)

    def judge(state):
        """What costs time, with no transaction open. None, or a short result, where `write` refuses or repeats on this same state."""
        if state['status'] != 'approved' or (expected_revision is not None and state['latest'] != expected_revision): return None
        revision = state['latest']
        contract = load(ledger, state, revision)[0]
        if _unseen_record(contract, state): return None
        tree = artifact_sha
        from .verifiers import artifact as identities
        if not identities.is_git(ledger.project) and any(m['verifier']['type'] != 'owner-manual' for m in contract['milestones']):
            tree = identities.canonical(ledger, tree)
        if namespaces.has_capability(state, 'sequential-engine'):
            from . import engine
            if not engine.root_ready(ledger, state['selector'], artifact=tree): return tree, False, None
        from . import verification_evidence
        for milestone in contract['milestones']:
            candidates = [v for v in state['verdicts'] if v['milestone'] == milestone['id'] and v['revision'] <= revision]
            candidate = candidates[-1] if candidates else None
            if candidate and candidate['result'] == 'pass' and milestone['verifier']['type'] != 'owner-manual':
                assessment = verification_evidence.receipt_assessment(ledger, contract, milestone, revision,
                    candidate['receipt'], tree, task_id=state['task_id'],
                    require_bound=namespaces.has_capability(state, 'sequential-engine'), recorded_environment=True)
                if assessment and assessment['reusable'] and assessment['requires_record'] and not assessment['recorded']:
                    # its own write, hashed outside it; the event it adds makes this acceptance be judged once more
                    verification_evidence.record_reuse(ledger, name, milestone['id'], candidate['receipt'], tree, recorded_environment=True)
        return tree, True, milestone_views(contract, state, revision, ledger, artifact=tree, recorded_environment=True)

    def write(conn, state, judged):
        if expected_revision is not None and state['latest'] != expected_revision:
            raise LedgerError(f'Cannot accept: expected revision {expected_revision}, latest is {state["latest"]}. Read the current plan before accepting.')
        nonlocal repeat
        repeat = state['status'] == 'accepted' and state['accepted']['artifact_sha'] == artifact_sha
        if not repeat:
            if state['status'] != 'approved': raise LedgerError(f'Cannot accept: the plan is {state["status"]}, not approved.')
            revision = state['latest']
            contract, sha = load(ledger, state, revision)
            if _unseen_record(contract, state):
                raise LedgerError(f'Cannot accept: revision {state["approved"]["revision"]} was recorded by the machine and you have not seen it on the batch page. '
                                  'Nothing was written. Run `onecrew plan batch` (shows the page and prints its page-sha), then `onecrew owner '
                                  'batch-confirm --reference "<lời của chủ>" --page-sha <mã trang vừa in>`.')
            tree, ready, views = judged
            if not ready:
                from . import engine
                if engine.handoff_evidence(ledger, state['selector']):
                    raise LedgerError('Cannot accept: the current project or requested artifact differs from the verified handoff. Preserve the changes and reconcile them; no old receipt certifies this tree.')
                raise LedgerError('Cannot accept: workflow nodes, integration and authorized delivered-artifact handoff are not verified.')
            missing = [v['id'] for v in views if v['state'] != 'passed' and not v.get('stale')]
            elsewhere = [v for v in views if v.get('stale')]
            if elsewhere:
                details = [f'Cannot accept artifact {tree}: every milestone needs a passing verdict valid for exactly that artifact.']
                for view in views:
                    last = view['last_verdict']
                    if last and last['result'] == 'pass':
                        details.append(f'{view["id"]} passed on {last["artifact_sha"]}.')
                stale = [f'{v["id"]}: ' + ', '.join(v.get('stale_reasons') or ['artifact changed']) for v in elsewhere]
                details.append('Stale milestones: ' + '; '.join(stale) + '.')
                if missing:
                    details.append('No passing verdict for milestone ' + ', '.join(missing) + '.')
                details.append('Inspect plan show and re-run the named stale milestones in their execution environment.')
                if any(contracts.verifier_inputs(m) for m in contract['milestones']):
                    details.append('An intermediate receipt may cover only its declared inputs. Get the full delivery sha '
                                   f'from `verdict artifact --plan {name}`.')
                raise LedgerError(' '.join(details))
            if missing: raise LedgerError('Cannot accept: no passing verdict for milestone ' + ', '.join(missing) + '.')
            if namespaces.has_capability(state, 'finding-register'):
                from .findings import list_findings
                # KHOASO46: missing-milestone, open-finding and delegation refusals are unchanged, inside this write transaction.
                open_findings = list_findings(ledger, name, task_id=state['task_id'], open_only=True)
                if open_findings:
                    raise LedgerError('Cannot accept: unresolved findings ' + ', '.join(f['id'] for f in open_findings) + '.')
            _refuse_undelegated(ledger, conn, state['task_id'], contract)
            carried = {v['id']: v['carried_from'] for v in views if v.get('carried_from')}
            from .retention import pin_evidence
            pin_evidence(ledger, name, tree,
                         strict=any(m['verifier']['type'] != 'owner-manual' for m in contract['milestones']))
            emit(ledger, conn, state['task_id'], 'plan.accepted', {'plan': name, 'revision': revision, 'sha': sha, 'by': by, 'reference': reference,
                                                                    'artifact_sha': tree, 'receipts': {v['id']: v['last_verdict']['receipt'] for v in views},
                                                                    **({'carried': carried} if carried else {}), **session_info()})

    repeat = False
    judged_write(ledger, name, 'Accepting the result', judge, write)
    with after_record(f'the acceptance of plan {name}'):
        from . import active_plan, outcome
        active_plan.export(ledger, name)
        outcome.note(ledger, name)
        from . import donrac
        donrac.after_end(ledger, name)          # DONRAC47: after the record; never raises
        if not repeat:                        # THEODOI46: a look at the tokens, last: the acceptance is already written out; it never raises
            from . import cost_review
            cost_review.after_accept(ledger, name)
        return _show(ledger, name)


def revert_record(ledger, name, by, reference):
    """DUYETMUC47: the owner goes back to the revision THEY approved last: a new revision with exactly that content, approved by the owner. The
    records since are dropped; code already written under them is not undone."""
    require_owner(by, 'Going back to your approved revision'); text_field(reference, 'reference', 500)
    with ledger.transaction(write=True) as conn:
        state = anchor_events(ledger, conn, name)
        running, owner = state['approved'], state['owner_approved']
        if state['status'] in ('accepted', 'closed'): raise LedgerError(f'Plan {name} is {state["status"]}; nothing to go back to.')
        if not running or not running.get('recorded'):
            raise LedgerError(f'Plan {name} already runs on a revision you approved; no machine record to undo. Nothing was written.')
        contract = load(ledger, state, owner['revision'])[0]
        revision = state['latest'] + 1
        sha = contracts.write_revision(ledger, state['selector'], revision, contract, conn=conn)
        first = state['revisions'][owner['revision']]
        emit(ledger, conn, state['task_id'], 'plan.amended', {
            'plan': state['name'], 'revision': revision, 'from_revision': state['latest'], 'sha': sha,
            'parent_sha': state['revisions'][state['latest']]['sha'], 'reason': f'back to revision {owner["revision"]}, which the owner approved',
            'goal_sources': [], 'presentation_stale': bool(first.get('presentation_stale')), 'author': 'onecrew', 'title': contract['title'],
            'content_author': first.get('content_author') or first.get('author'),
            'acceptance_diff': {'classification': 'none', 'summary': 'the owner-approved text again', 'compared_with': owner['revision'], 'changes': []}})
        carried = {k: owner[k] for k in CARRIED if k in owner}
        if 'baseline' in carried: carried['baseline'] = _bare_baseline(carried['baseline'])
        emit(ledger, conn, state['task_id'], 'plan.approved', {**carried, 'plan': state['name'], 'revision': revision, 'sha': sha, 'by': by,
                                                                'reference': reference, **session_info()})
        if owner['revision'] in state['pins']:
            emit(ledger, conn, state['task_id'], PINS_KIND, {'plan': state['name'], 'revision': revision, 'files': state['pins'][owner['revision']]})
    with after_record(f'the return of plan {name} to your approved revision'):
        from . import active_plan; active_plan.export(ledger, name, take_over=True)
        return _show(ledger, name)


def _unseen_record(contract, state):
    """BAMHIEN: the owner sees a machine-recorded revision before accepting it. derive() builds state['batch_seen'] from this plan's own
    anchor events only, one per plan.batch_seen: a set of revision numbers (int) of this plan, the type of running['revision'].
    owner_gate: the machine records a revision (running['recorded']) only under a contract that has owner_gate."""
    running = state['approved']
    return bool(contract.get('owner_gate') and running.get('recorded') and running['revision'] not in state['batch_seen'])


def batch_check(ledger, by, reference, page_sha):
    """Read-only: the owner, and the page sha against the page built now. Returns the items."""
    require_owner(by, 'Confirming the batch page'); text_field(reference, 'reference', 490)
    from . import report
    items = report.batch_items(ledger.state_root, ledger.project_id)
    if not items or report.page_sha(items) != page_sha:
        raise LedgerError('Cannot confirm: the batch page changed or is empty, so --page-sha is not the page there is now. Nothing was written. '
                          'Read plan batch again.')
    return items


def _batch_mark(ledger, conn):
    """The last event of this project that the batch page reads: a plan, its verdicts or what a judgement reads."""
    return conn.execute("SELECT MAX(e.seq) FROM events e JOIN tasks t ON t.id=e.task_id WHERE t.project_id=? AND (kind LIKE 'plan.%' OR "
                        f"kind LIKE 'verdict.%' OR kind LIKE 'milestone.%' OR {_JUDGED_EVENTS})", (ledger.project_id,)).fetchone()[0]


def _judged_batch(ledger, judge, write):
    """judged_write for the whole page: judge() hashes with no transaction open; write(conn, judged) only if no plan of the project moved."""
    for _ in range(JUDGE_ATTEMPTS):
        with ledger.transaction() as conn:
            seen = None if conn is None else _batch_mark(ledger, conn)
        judged = judge()
        with ledger.transaction(write=True) as conn:
            if _batch_mark(ledger, conn) == seen: return write(conn, judged)
    raise LedgerError(f'Cannot confirm: the plans of this project changed while the batch page was built, {JUDGE_ATTEMPTS} times in a row; '
                      'nothing was written. Run the command again when they are quiet.')


def _accept_items(items, accept_one):
    """The internal items of a confirmed page, one by one: (accepted, refused). A ledger that is held or cannot be written refuses that item only,
    so what the earlier ones wrote stays in the result."""
    accepted, refused = [], []
    for item in (i for i in items if i['type'] == 'internal'):
        try:
            accept_one(item)
            accepted.append({'plan': item['plan'], 'revision': item['revision'], 'artifact_sha': item['artifact']})
        except (LedgerError, sqlite3.Error, OSError, ValueError, subprocess.SubprocessError) as error:
            refused.append({'plan': item['plan'], 'revision': item['revision'], 'why': str(error),
                            **({'ledger': True} if isinstance(error, sqlite3.Error) else {})})
    return accepted, refused


def batch_confirm(ledger, by, reference, page_sha):
    """The owner confirms the `plan batch` page they saw: plan.batch_seen (not an approval); internal plans go through accept()."""
    seen = []

    def write(conn, items):
        for item in (i for i in items if i['type'] == 'recorded'):
            state = anchor_events(ledger, conn, item['anchor'])
            emit(ledger, conn, state['task_id'], SEEN_KIND, {'plan': state['name'], 'revision': item['revision'], 'sha': item['sha'], 'page_sha': page_sha,
                                                             'reference': reference, 'by': by, **session_info()})
            seen.append({'plan': state['name'], 'revision': item['revision']})
        return items

    # KHOASO47: the page hashes the trees of the internal plans, so it is built with no transaction open; another page writes nothing.
    items = _judged_batch(ledger, lambda: batch_check(ledger, by, reference, page_sha), write)
    from . import cost_review
    with cost_review.once():          # several plans in one command: no token look per plan
        accepted, refused = _accept_items(items, lambda item: accept(ledger, item['anchor'], by, 'gộp: ' + reference, item['artifact'],
                                                                     expected_revision=item['revision']))
    return {'page_sha': page_sha, 'seen': seen, 'accepted': accepted, 'refused': refused}


def close(ledger, name, by, reference, *, dry_run=False):
    """DONGVIEC: the owner closes a plan that is proposed, approved or stopped_with_report (`onecrew owner close <plan> --reference R`): one
    plan.closed event by the owner with the owner's words and the status it had; nothing is deleted (events, evidence and files stay). Refused,
    with nothing written, for an accepted or already closed plan, for an old `plan:` anchor (the old version reads it: a class-B event there is
    refused by compat), and inside an AI session (require_owner). `dry_run`: the same checks, then what would be closed, and nothing is written.
    Afterwards the engine runs nothing for it, plan digest and the tracking page count it as closed, and the active plan the hooks follow is
    exported with closed_by=owner_close, so the hooks stop governing it (option dong-bo-giam-sat; a plan closed by a stop answer keeps the old
    behaviour)."""
    require_owner(by, 'Closing a plan')
    reference = text_field(reference, 'reference', 500)
    with ledger.transaction(write=not dry_run) as conn:
        state = anchor_events(ledger, conn, name)
        if not state['selector'].startswith(namespaces.NAMESPACED):
            raise LedgerError(f'Cannot close {state["name"]}: it is an old plan ({state["selector"]}) that older OneCrew versions still read; '
                              'owner close only closes plans made by this version. Nothing was written.')
        if state['status'] not in CLOSABLE:
            raise LedgerError(f'Cannot close {state["name"]}: the plan is {state["status"]}; only a proposed, approved or stopped plan can be closed. '
                              'Nothing was written.')
        record = {'plan': state['name'], 'revision': state['latest'], 'previous_status': state['status'], 'by': by, 'reference': reference,
                  'reason': reference, 'closed_by': CLOSED_BY_OWNER, 'effect': 'closed', 'grants_authority': False}
        if dry_run:
            return {'dry_run': True, 'would_close': record, 'plan': state['name'], 'anchor': state['selector'], 'status': state['status'],
                    'written': False}
        emit(ledger, conn, state['task_id'], 'plan.closed', dict(record, **session_info()))
    from . import active_plan, outcome
    active_plan.export(ledger, state['selector'])          # the hooks read the exported file: it now says closed_by owner_close
    outcome.note(ledger, state['selector'])
    from . import donrac
    donrac.after_end(ledger, state['selector'])     # DONRAC47
    return dict(_show(ledger, state['selector']), closed_now=record)


def _advice_view(event, sha, state=None):
    """The advisor's answers for `plan show` (objections included, never filtered), or None before `plan advise`.

    With `state` (derive's result), the review round and the lead's answers of this review are added. Without it, the
    view is the one it always was."""
    if not event: return None
    view = {k: event.get(k) for k in ('model', 'provider', 'independence', 'usable', 'answers', 'gaps', 'receipt', 'at')} | {'current': event.get('sha') == sha}
    if state is not None:
        from . import plan_rounds
        view.update(plan_rounds.view(state, event.get('revision'), event))
        if 'issues' in event: view.update(issues=plan_rounds.issues(state, event), checks=event.get('checks'))
    return view


def show(ledger, name, revision=None):
    """A read: it judges the evidence against the tree now and stores nothing in the project, or it raises (ReadIsolationFailed) and has no result.
    A door that acts reports its effect through _show: a failed read must not make a recorded effect look failed."""
    from .verifiers import command
    with command.leaves_no_objects():
        return _show(ledger, name, revision)


def _show(ledger, name, revision=None):
    from . import step0
    with ledger.transaction() as conn:
        state = anchor_events(ledger, conn, name)
        revision = revision or state['latest']
        contract, sha = load(ledger, state, revision)
        approved = state['approved'] if state['approved'] and state['approved']['revision'] == revision else None
        ticked = set(approved['ticked']) if approved else set()
        items = [dict(i, runs=i['tier'] == 'must' or (i['tier'] == 'should' and i['id'] in ticked)) for i in contract['items']]
        requests = [r for r in ledger.requests(state['task_id']) if r['question'].get('action', {}).get('type') == 'v2.plan_stopped']
        target = resolve(ledger, state)
        frozen = target['frozen'] if target and revision in (state['latest'], target['revision']) else None
        out = {'plan': state['name'], 'anchor': state['selector'], 'status': state['status'], 'revision': revision, 'latest_revision': state['latest'], 'sha': sha,
                'approved_revision': state['owner_approved']['revision'] if state['owner_approved'] else None,
                **({'recorded_revision': state['approved']['revision'], 'based_on_owner_revision': state['approved']['based_on_owner_revision']}
                   if state['approved'] and state['approved'].get('recorded') else {}),
                # status 'approved' only says it may run
                **({'approved_by_owner': bool(state['approved']) and not state['approved'].get('recorded'),
                    'owner_approved_revision': state['owner_approved']['revision'] if state['owner_approved'] else None,
                    'recorded_amendments': [{k: r[k] for k in ('revision', 'owner_revision', 'kinds', 'by')} for r in state['recorded']]}
                   if state['recorded'] or contract.get('owner_gate') else {}),
                'revisions': [{'revision': r, 'sha': p['sha'], 'reason': p.get('reason')} for r, p in sorted(state['revisions'].items())],
                'contract': dict(contract, items=items),
                'step0': step0.step0_status(conn, state['task_id'], revision), 'size': contract['size'],
                'origin': contract.get('origin'), 'decisions': contract.get('decisions'), 'advice': _advice_view(state['advice'].get(revision), sha, state),
                'stop': dict(contracts.stop_limits(contract), repairs_used=sum(v['failures'] for v in milestone_views(contract, state, revision))),
                'attention': {'questions_limit': contract['attention']['questions'], 'questions_used': len(requests),
                              'exceeded': state['exceeded']},
                'questions': [{'request': r['id'], 'revision': r['revision'], 'state': r['state']} for r in requests],
                'anchor_task': state['task_id'], 'state_root': str(ledger.state_root)}
        if namespaces.has_capability(state, 'finding-register'):
            from . import findings
            out['open_findings'] = [item['id'] for item in findings.list_findings(ledger, name, task_id=state['task_id'], open_only=True)]
        from . import verdict as verdicts
        tried = verdicts.trial_summary(conn, state['task_id'], revision)
        if tried: out['trials'] = tried                  # DOTHU47: absent when nothing was tried, so older output is unchanged
        from . import goal_history
        out['goal_history'] = goal_history.view(ledger, state, revision, contract)
        if state['status'] == 'proposed' and revision == state['latest'] and step0.advice_pending(ledger, contract, sha, state['advice'].get(revision)):
            out['next_step'] = f'onecrew plan advise {state["selector"]}'
        if frozen: out['frozen'] = frozen
        out.update({key: state[key] for key in ('workflow_version', 'capabilities') if key in state})
        if state.get('closed'): out['closed'] = state['closed']
    # Git and verifier input comparisons must not hold a rollback-journal reader.
    views = views_for(ledger, contract, state, revision)
    if frozen:
        views = [dict(v, frozen=v['id'] in frozen['frozen']) for v in views]
    return dict(out, milestones=views)
