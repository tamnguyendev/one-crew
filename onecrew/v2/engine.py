"""W06/W14a: one-slot adapter over shared ready_batch and Control admission.

Executors own their existing Control lifecycle. A callback cannot publish an
artifact until that attempt is settled; uncertainty holds the slot for existing
reconciliation. This module never launches a provider or implements recovery.
"""
import copy
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import dependency_core
from ..ledger import LedgerError, canonical, content_hash
from ..snapshots import Snapshots
from ..task_intake import submit
from . import authority, estimates, executors, internal_plan as ip, namespaces, plan as plans, progress_track, source_tools

STATES = {'produced': 1, 'verified': 2, 'accepted': 3}
KINDS = ('plan.revised', 'node.started', 'node.produced', 'node.verification', 'node.accepted', 'node.held', 'node.resumed')


def _fresh(nodes):
    records = dependency_core.initial_node_states(nodes)
    for record in records.values():
        record.update(state=None, artifact=None, attempt=None, early_runs={}, inputs={})
    return records


def mark_epoch(ledger, selector):
    """dev22 (A-lite, owner 10/11): the first engine write under this checkout policy marks the root's policy epoch; a node verification
    published before it does not make the node verified (it is checked again)."""
    from . import policy_epoch
    with ledger.transaction(write=True) as conn:
        root = plans.anchor_events(ledger, conn, selector)
        if root['status'] in ('accepted', 'closed'): return None
        return policy_epoch.ensure(ledger, root['task_id'], conn)


def state(ledger, selector, conn=None):
    if conn is None:
        with ledger.transaction() as connection:
            return state(ledger, selector, connection)
    root = plans.anchor_events(ledger, conn, selector)
    from . import policy_epoch
    epoch = policy_epoch.seq(conn, root['task_id'])
    keeps_history = root['status'] in ('accepted', 'closed')       # an accepted root keeps its history
    marks = ','.join('?' for _ in KINDS)
    events = conn.execute(f'SELECT seq,kind,payload FROM events WHERE task_id=? AND kind IN ({marks}) ORDER BY seq', (root['task_id'], *KINDS)).fetchall()
    definition, records, internal_revision, contract_sha, contract_revision = None, {}, 0, None, None
    store = Snapshots(ledger.state_root)
    for event in events:
        payload = json.loads(event['payload'])
        if event['kind'] == 'plan.revised':
            updated = json.loads(store.read_blob(payload['definition']))
            if content_hash(updated) != payload['definition_sha']:
                raise LedgerError('Internal definition hash mismatch.')
            affected=ip.affected_revision(definition['nodes'] if definition else [],updated['nodes'],
                                          contract_changed=contract_sha!=payload['contract_sha'])
            fresh = _fresh(updated['nodes'])
            for nid, record in fresh.items():
                record['valid_internal_revisions']=[payload['internal_revision']]
                if nid in records:
                    if nid not in affected:
                        fresh[nid] = copy.deepcopy(records[nid])
                        fresh[nid]['valid_internal_revisions']=list(dict.fromkeys(records[nid].get('valid_internal_revisions',[])+[payload['internal_revision']]))
                    else:
                        record['generation'] = records[nid]['generation'] + 1
                        record['early_runs'] = copy.deepcopy(records[nid]['early_runs'])
            definition, records = updated, fresh
            internal_revision, contract_sha, contract_revision = payload['internal_revision'], payload['contract_sha'], payload['revision']
            continue
        nid = payload.get('node')
        if (nid not in records or payload.get('generation') != records[nid]['generation']
                or payload.get('internal_revision') not in records[nid].get('valid_internal_revisions',[internal_revision])):
            continue
        record = records[nid]
        if event['kind'] == 'node.started':
            record.update(phase='running', child=payload['child'], attempt=payload['attempt'], inputs=payload.get('inputs', {}),
                          source=payload.get('source'), source_error=payload.get('source_error'))   # R13: the engine's source capture
            for dependency in payload.get('early_dependencies', []):
                record['early_runs'][dependency] = record['early_runs'].get(dependency, 0) + 1
        elif event['kind'] == 'node.produced':
            record.update(phase='complete', state='produced', artifact=payload['artifact'], receipt=payload['receipt'])
        elif event['kind'] == 'node.verification':
            record['verification_receipt'] = payload['receipt']
            record['verification_result'] = payload['result']
            record.pop('needs_recheck', None)
            if payload['result'] == 'pass':
                if keeps_history or policy_epoch.fresh(event['seq'], epoch): record.update(phase='complete', state='verified')
                else: record.update(needs_recheck=True, recheck_note=policy_epoch.NOTE)   # stays produced: eligible, accept_node, handoff wait
        elif event['kind'] == 'node.accepted':
            # review of dev22 (P1): an internal acceptance made before the policy epoch of a root that is not accepted does not count: the
            # node needs a new check (it stays produced, so engine.verify takes it), and is accepted again after it
            if keeps_history or policy_epoch.fresh(event['seq'], epoch): record['state'] = 'accepted'
            else: record.update(needs_recheck=True, recheck_note=policy_epoch.NOTE)
        elif event['kind'] == 'node.held':
            record.update(phase='held', reason=payload['reason'], classification=payload.get('classification'))
            record.update({k: payload[k] for k in ('trigger', 'cleanup', 'process_receipt', 'recovery_action', 'exit_code', 'stderr', 'cause') if k in payload})
            if payload.get('candidate'): record['retained_candidate'] = payload['candidate']
        elif event['kind'] == 'node.resumed':
            fresh = _fresh([next(item for item in definition['nodes'] if item['id'] == nid)])[nid]
            fresh.update(generation=record['generation'] + 1, early_runs=copy.deepcopy(record['early_runs']))
            if payload.get('resume_artifact'):                   # W36: the continuation starts from the partial candidate
                fresh.update(resume_artifact=payload['resume_artifact'], continues=payload.get('continues_attempt'))
            fresh['valid_internal_revisions']=[internal_revision]
            records[nid] = fresh
    approved = root['approved'] or {}
    inflight, active_nodes = False, []
    definitions={node['id']:node for node in definition['nodes']} if definition else {}
    for nid, node in definitions.items():
        # NHANVAI: the sub-task's display label, and the sub-tasks it still waits for: its depends whose declared state is not reached
        # yet (the same rank eligible() uses: a held or failed upstream counts as not reached), in the order the plan declares them
        if nid in records:
            records[nid]['role'] = node.get('role')
            records[nid]['waits_for'] = [edge['node'] for edge in node['depends']
                                         if edge['node'] in records and _rank(records[edge['node']]) < STATES[edge['requires']]]
    for nid,record in records.items():
        if record['attempt']:
            attempt = conn.execute('SELECT status FROM attempts WHERE id=?', (record['attempt'],)).fetchone()
            if attempt and attempt['status'] != 'settled':
                inflight = True
                active_nodes.append({'node':nid,'attempt':record['attempt'],'write':definitions[nid]['write']})
    from . import finding_scope, runtime_unknowns
    failed_blockers={}
    if definition:
        failure_projection=ip.influence_projection(definition['nodes'])
        for nid,record in records.items():
            if record.get('verification_result')=='fail':
                for target in dependency_core.affected_tasks(failure_projection,[nid]):
                    failed_blockers.setdefault(target,[]).append(nid)
    return {'root': root['task_id'], 'selector': root['selector'], 'root_status': root['status'],
            'contract_revision': approved.get('revision'), 'contract_sha': approved.get('sha'),
            'definition_contract_revision': contract_revision, 'definition_contract_sha': contract_sha,
            'internal_revision': internal_revision, 'definition': definition, 'nodes': records, 'inflight': inflight,
            'active_nodes':active_nodes,'capabilities':list(root.get('capabilities',())),
            'unknown_blockers': runtime_unknowns.blockers(ledger, root['selector'], conn),
            **_finding_view(finding_scope.holds(ledger, root['selector'], definition['nodes'] if definition else [], conn)),
            'request_blockers': finding_scope.request_blockers(ledger, root['selector'], definition['nodes'] if definition else [], conn),
            'failed_blockers':failed_blockers,
            'role_area_report': ip.role_area_report(definition['nodes'], definition.get('roles')) if definition else [],   # NHANVAI: reported, not refused
            **({'tool_claims': _open_claims(conn, root['task_id'], records)} if 'execution-mode' in root.get('capabilities', ()) else {})}


def _finding_view(holds):
    return {'finding_blockers': holds['blockers'], 'finding_covered': holds['covered']}


def _open_claims(conn, task_id, records):
    """2.4-C (review C-R03/C-R04): the tools runs claimed and not released, for the node's current generation; a claim past its expiry
    (twice the node's execution cap plus a minute: its controller is gone) no longer holds."""
    import datetime as dt
    from ..ledger import utcnow
    claims = {}
    for row in conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='workflow.mode' AND json_extract(payload,'$.mode')='tools' "
                            "AND json_extract(payload,'$.claim') IS NOT NULL ORDER BY seq", (task_id,)):
        payload = json.loads(row['payload'])
        if payload.get('phase') == 'claimed': claims[payload['claim']] = payload
        else: claims.pop(payload['claim'], None)
    now = dt.datetime.fromisoformat(utcnow())
    return [{'node': c['node'], 'generation': c['generation'], 'claim': c['claim']} for c in claims.values()
            if c['node'] in records and records[c['node']]['generation'] == c['generation'] and dt.datetime.fromisoformat(c['expires']) > now]


def _rank(record):
    return 0 if record['phase'] == 'held' or record.get('verification_result')=='fail' else STATES.get(record.get('state'), 0)


def _early_key(upstream, record):
    return upstream + ':' + str(record.get('artifact'))


def eligible(view, nid):
    if view['root_status'] != 'approved' or _input_blocks(view, nid):
        return {'ready': False, 'reason': 'Root is not approved or this node has an unresolved fact/finding'}
    if view['definition'] is None or nid not in view['nodes']:
        return {'ready': False, 'reason': 'No internal node ' + nid}
    record = view['nodes'][nid]
    if record['phase'] != 'pending':
        return {'ready': False, 'reason': nid + ' is already ' + record['phase']}
    node = next(node for node in view['definition']['nodes'] if node['id'] == nid)
    early = []
    for edge in node['depends']:
        upstream = view['nodes'][edge['node']]
        if _rank(upstream) < STATES[edge['requires']]:
            return {'ready': False, 'reason': edge['node'] + ' requires ' + edge['requires']}
        if edge['requires'] == 'produced' and _rank(upstream) < STATES['verified']:
            key = _early_key(edge['node'], upstream)
            advance = edge.get('advance')
            if not advance or record['early_runs'].get(key, 0) >= advance['limit']:
                return {'ready': False, 'reason': 'Bounded advance exhausted or absent for ' + edge['node']}
            early.append(key)
    return {'ready': True, 'reason': 'Every dependency satisfies its declared state', 'early_dependencies': early}


def _slot_limit(view,slots):
    if type(slots) is not int or slots not in (1,2): raise LedgerError('Common engine slots must be 1 or 2; advanced resource scheduling is separate.')
    if slots==2 and 'parallel-engine' not in view.get('capabilities',()):
        raise LedgerError('This root did not declare the parallel-engine capability.')
    return slots


def _ready(view,slots=1):
    # State requirements become the existing scheduler's dependency tokens. It
    # alone chooses order and disjoint ownership; this adapter supplies slots.
    _slot_limit(view,slots)
    tasks, done, blocked = [], [], {}
    active=view.get('active_nodes',[])
    available=max(0,slots-len(active))
    owned=[path for item in active for path in item['write']]      # W14b: compared case-folded (dependency_core.owned_overlap)
    if view['definition'] and view['root_status'] == 'approved':
        for node in view['definition']['nodes']:
            nid, record = node['id'], view['nodes'][node['id']]
            rank = _rank(record)
            done.extend(nid + '@' + status for status, value in STATES.items() if rank >= value)
            if record['phase'] != 'pending': done.append(nid)
            dependencies = [edge['node'] + '@' + edge['requires'] for edge in node['depends']]
            if not eligible(view, nid)['ready'] or not available or dependency_core.owned_overlap(owned, node['write']):
                blocked[nid] = True
            tasks.append({'id': nid, 'owned': node['write'], 'depends_on': dependencies})
    if 'execution-mode' in view.get('capabilities', ()):
        # 2.4-C (opt-in): an exclusive resource is not only a shared write - one node's read of a file another writes, or a shared
        # `resources` label, also keeps two nodes apart (against the active nodes and between the two of a batch)
        from . import execution_mode
        blocked.update(execution_mode.exclusive_blocks(view))
        definitions = {node['id']: node for node in view['definition']['nodes']} if view['definition'] else {}
        batch = dependency_core.ready_batch({'plan': {'tasks': tasks}, 'done': done, 'branch_errors': blocked})
        while len(batch) == 2 and execution_mode.conflicts(definitions[batch[0]['id']], definitions[batch[1]['id']]):
            blocked = dict(blocked, **{batch[1]['id']: True})
            batch = dependency_core.ready_batch({'plan': {'tasks': tasks}, 'done': done, 'branch_errors': blocked})
        return batch[:available]
    return dependency_core.ready_batch({'plan': {'tasks': tasks}, 'done': done, 'branch_errors': blocked})[:available]


def ready(ledger, selector, *, slots=1):
    return _ready(state(ledger, selector),slots)


def _event(ledger, conn, view, nid, kind, **payload):
    plans.emit(ledger, conn, view['root'], kind, dict(plan=namespaces.parse(view['selector'])[0],
               revision=view['contract_revision'], internal_revision=view['internal_revision'], node=nid,
               generation=view['nodes'][nid]['generation'], **payload))


def _source_capture(ledger, item):
    """R13 P1-S: (capture key, None) of the node's read+write scope in the project as the engine observes it when it admits an attempt:
    the HEAD and the working-tree bytes, uncommitted edits, new files and deletions included (Snapshots.capture). (None, reason) when the
    scope cannot be captured; the attempt still runs as before, and the verifier then finds its candidate unverifiable instead of
    choosing another baseline."""
    paths = sorted(set(list(item.get('read') or []) + list(item.get('write') or [])))
    if not paths: return None, 'the node has no file scope to capture'
    try:
        return Snapshots(ledger.state_root).capture(ledger.project, paths), None
    except (LedgerError, OSError, ValueError, subprocess.SubprocessError) as error:
        return None, 'source capture failed: ' + str(error)[:300]


def _forecast(ledger, view, key, reason):
    if view['definition'] is None: return
    estimates.observe_internal(ledger,view['selector'],reason=reason,evidence=['internal-plan:'+str(view['internal_revision'])])


def _publication_current(current, original, nid):
    return (current['root_status'] == 'approved'
            and current['contract_sha'] == original['contract_sha']
            and current['contract_revision'] == original['contract_revision']
            and nid in current['nodes']
            and original['internal_revision'] in current['nodes'][nid].get('valid_internal_revisions',[current['internal_revision']])
            and ip.without_labels(next((node for node in current['definition']['nodes'] if node['id']==nid),None))==ip.without_labels(next((node for node in original['definition']['nodes'] if node['id']==nid),None))
            and not _input_blocks(current, nid)
            and current['nodes'][nid]['generation'] == original['nodes'][nid]['generation'])


def _input_blocks(view, nid):
    pending, seen = [nid], set()
    nodes = {node['id']: node for node in (view['definition'] or {}).get('nodes', [])}
    while pending:
        target = pending.pop()
        if target in seen: continue
        seen.add(target)
        # A node's OWN failed verification is not an input block: the same generation may be checked again (T38c
        # "superseded failure") or repaired. Its dependents, and any upstream failure, do block.
        failed = [source for source in view.get('failed_blockers', {}).get(target, []) if not (target == nid and source == nid)]
        # A finding holds a node and (through affected_tasks) its dependents, so an upstream hold normally holds `nid` too. The one
        # exception is W21/W19: a prepared repair releases the nodes it re-issues from that finding; an upstream node the same finding
        # still holds (in scope, already verified, not re-issued) then no longer blocks them — otherwise the repair could never run.
        own = set(view.get('finding_blockers', {}).get(nid, []))
        findings_ = [f for f in view.get('finding_blockers', {}).get(target, []) if target == nid or f in own]
        if view.get('unknown_blockers', {}).get(target) or view.get('request_blockers', {}).get(target) or findings_ or failed: return True
        pending.extend(edge['node'] for edge in nodes.get(target, {}).get('depends', []))
    return False


def _retain(ledger, conn, original, nid, reason, **evidence):
    # Reference the execution's original identities, never a newer generation.
    _event(ledger, conn, original, nid, 'node.result_retained', reason=reason,
           contract_sha=original['contract_sha'], grants_delivery=False, **evidence)


def _rounds_exhausted(ledger, conn, view, nid, candidate, body):
    """2.4-A (review A-R02): a node with `sources` that answers another continuation past its max_rounds (or on chain evidence that cannot be
    read) is not continued again: it is held (`rounds_exhausted`) with the chain's receipts as evidence. None for any other partial result."""
    block = (body or {}).get('source') if isinstance(body, dict) else None
    if not isinstance(block, dict) or not block.get('rounds_exhausted'): return None
    reason = ('2.4-A: the node asked for another round after its ' + str(block.get('max_rounds')) + ' reading rounds'
              + (' (the chain evidence cannot be read: ' + str(block.get('chain_problem'))[:300] + ')' if block.get('chain_problem') else '')
              + '; held, not continued')
    _event(ledger, conn, view, nid, 'node.held', reason=reason, classification='rounds_exhausted', candidate=candidate,
           evidence=list(block.get('chain_receipts') or [])[:200])
    return {'node': nid, 'state': 'held', 'classification': 'rounds_exhausted', 'candidate': candidate}


def _knowledge_gate(ledger, conn, view, nid, candidate, attempt_id):
    """2.4-B: recheck what the candidate of `attempt_id` was given before it is published or verified (working_context.decide, the one
    decision the consumer views use too). None when it may be published; otherwise the result of _knowledge_apply."""
    from . import working_context
    gate = working_context.decide(ledger, Snapshots(ledger.state_root), view['selector'], nid, attempt_id, receipt_key=candidate.get('receipt'))
    return None if gate['action'] == 'publish' else _knowledge_apply(ledger, conn, view, nid, candidate, attempt_id, gate)


def _knowledge_apply(ledger, conn, view, nid, candidate, attempt_id, gate):
    """2.4-B: act on a decision that is not `publish`, inside the caller's write transaction.
      * input_changed (only an input it consumed was built on knowledge or sources that changed): held at once (`input_changed`, naming
        the producers and ids); re-running it on the same input cannot help, re-opening the producer is the existing repair path;
      * recheck (its own record): the candidate is kept (node.result_retained) and the node continues in a new generation that receives
        the delta, carrying the candidate (a changed source also re-pins the tree and opens a new round allowance), inside the root's
        remaining calls and at most working_context.MAX_RECHECKS times, never with a budget reset; otherwise held (`knowledge_changed`)."""
    from . import working_context
    if gate['action'] == 'input_changed':
        summary = {'critical': gate['upstream'][:20], 'notes': gate['notes'][:20], 'delivered_event': gate['row']}
        text = 'an input was built on knowledge or sources that changed: ' + '; '.join(
            u['node'] + ' (' + ', '.join(str(i) for i in u['ids'][:5]) + ')' for u in gate['upstream'][:5])
        _event(ledger, conn, view, nid, 'node.held', reason='2.4-B: ' + text[:900] + '; held without a recheck (the input is fixed): re-open '
               'the producer to repair', classification='input_changed', knowledge_changed=summary, **({'candidate': candidate} if candidate else {}))
        return {'node': nid, 'state': 'held', 'classification': 'input_changed', 'knowledge_changed': summary,
                **({'candidate': candidate} if candidate else {})}
    summary = {'critical': gate['critical'][:20], 'notes': gate['notes'][:20], 'delivered_event': gate['row']}
    item = next(node for node in view['definition']['nodes'] if node['id'] == nid)
    done = sum(1 for row in conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='node.resumed' AND json_extract(payload,'$.node')=?",
                                         (view['root'], nid)) if json.loads(row['payload']).get('knowledge_changed'))
    root = plans.anchor_events(ledger, conn, view['selector'])
    text = 'the knowledge or sources delivered to this candidate changed: ' + '; '.join(
        str(c.get('id') or c.get('path') or c.get('node')) + ' (' + c['reason'] + ')' for c in summary['critical'][:5])
    if done < working_context.MAX_RECHECKS and ip.ceilings(ledger, conn, root)['remaining_calls'] >= item['budget_calls']:
        repin = any('path' in c for c in summary['critical'])     # a file it read changed: a newly pinned tree, a new round allowance
        _retain(ledger, conn, view, nid, 'Candidate not published: ' + text, candidate=candidate, attempt=attempt_id, knowledge_changed=summary)
        _event(ledger, conn, view, nid, 'node.resumed', resume_artifact=candidate['artifact'], continues_attempt=attempt_id,
               continuation={'remaining': 'recheck the result against the knowledge delta: ' + text[:1800]}, budget_reset=False,
               reason='2.4-B: ' + text[:900] + '; a new attempt rechecks it', knowledge_changed=summary, **({'repin': True} if repin else {}))
        return {'node': nid, 'state': 'continuing', 'generation': view['nodes'][nid]['generation'] + 1, 'continues_attempt': attempt_id,
                'knowledge_changed': summary, 'resume_artifact': candidate['artifact']}
    _event(ledger, conn, view, nid, 'node.held', reason='2.4-B: ' + text[:900] + '; held for a decision (no automatic recheck left)',
           classification='knowledge_changed', candidate=candidate, knowledge_changed=summary)
    return {'node': nid, 'state': 'held', 'classification': 'knowledge_changed', 'knowledge_changed': summary, 'candidate': candidate}


def _inputs_changed(ledger, selector, nid, inputs):
    """2.4-B (review B-R03): before a node is dispatched, the inputs it would consume: an artifact built on knowledge or sources that changed
    since holds it at once (input_changed), without a model call. None otherwise (also for a node without inputs)."""
    if not inputs: return None
    from . import working_context
    gate = working_context.decide(ledger, Snapshots(ledger.state_root), selector, nid, None, inputs=inputs)
    if gate['action'] != 'input_changed': return None
    with ledger.transaction(write=True) as conn:
        current = state(ledger, selector, conn)
        if current['nodes'][nid]['phase'] != 'pending': return None
        return _knowledge_apply(ledger, conn, current, nid, None, None, gate)


def publish_retained(ledger, selector, *, node=None):
    """A resolved fact can release a settled result without another model call."""
    mark_epoch(ledger, selector)                       # review of dev22 (P2): every first write of this OneCrew marks the epoch
    with ledger.transaction(write=True) as conn:
        root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        for nid, record in view['nodes'].items():
            if node is not None and nid!=node: continue
            if record['phase'] != 'running' or not _publication_current(view, view, nid): continue
            progress = progress_track.read(ledger, root['selector'], nid)
            if progress and progress['checkpoint']['status'] in ('blocked', 'waiting'): continue
            attempt = conn.execute('SELECT status FROM attempts WHERE id=?', (record['attempt'],)).fetchone()
            if not attempt or attempt['status'] != 'settled': continue
            for row in conn.execute("SELECT seq,payload FROM events WHERE task_id=? AND kind='node.result_retained' ORDER BY seq DESC", (view['root'],)):
                payload = json.loads(row['payload'])
                if (payload.get('node') != nid or payload.get('generation') != record['generation']
                        or payload.get('internal_revision') != view['internal_revision']
                        or payload.get('contract_sha') != view['contract_sha'] or payload.get('attempt') != record['attempt']):
                    continue
                candidate = payload.get('candidate')
                if not candidate: continue
                try:
                    body = json.loads(Snapshots(ledger.state_root).read_blob(candidate['receipt']))
                except ValueError:
                    body = {}                                        # an opaque receipt of another executor: never partial
                if isinstance(body, dict) and body.get('partial') is True:
                    # W36 (T07b E16): the retained candidate is partial (the worker paused with work left): it is never published as the
                    # node's result; a new attempt continues from it once the hold is clear
                    exhausted = _rounds_exhausted(ledger, conn, view, nid, candidate, body)
                    if exhausted: return dict(exhausted, released_retained=True)
                    _continue(ledger, conn, view, nid, candidate, record['attempt'], body.get('continuation'))
                    return {'node': nid, 'state': 'continuing', 'generation': record['generation'] + 1, 'resume_artifact': candidate['artifact'],
                            'continues_attempt': record['attempt'], 'released_retained': True}
                gated = _knowledge_gate(ledger, conn, view, nid, candidate, record['attempt'])          # 2.4-B
                if gated: return dict(gated, released_retained=True)
                from .retention import pin_evidence
                pin_evidence(ledger, root['selector'], candidate['artifact'])
                _event(ledger, conn, view, nid, 'node.produced', progress_status='unknown', retained_event=row['seq'], **candidate)
                return {'node': nid, 'state': 'produced', 'released_retained': True, **candidate}
    return adopt_managed(ledger, selector, node=node)


def adopt_managed(ledger, selector, *, node=None):
    """W37b/W36 (crash point d): the controller died after ManagedExecutor saved the `candidate` checkpoint and before the engine published
    it, so the node stays `running` on a settled attempt and nothing would ever run it again. On restart the engine adopts that saved, bound
    candidate exactly as `step` would have: published as node.produced (same attempt, no new process, no new charge), held when a pause was
    asked, continued when it is partial, retained when its inputs are held — or, when the node's generation has moved since, recorded as
    node.result_retained under the attempt's original identities (never published into the new generation). One adoption per call."""
    from . import managed_executor
    with ledger.transaction() as conn:
        root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        rows = [r for r in managed_executor.adoptable(ledger, conn, root['task_id']) if node is None or r['node'] == node]
    if not rows: return None
    mark_epoch(ledger, selector)                       # review of dev22 (P2): before the adoption writes
    adapter = managed_executor.ManagedExecutor(ledger, initialize=False)
    for row in rows:
        if 'pause_requested' in row['phases'] and 'paused' not in row['phases']:
            adapter._ack_pause(row['attempt'])          # the acknowledgement the crashed controller did not reach (the real safe point check)
    with ledger.transaction(write=True) as conn:
        root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        for row in managed_executor.adoptable(ledger, conn, root['task_id']):
            if node is not None and row['node'] != node: continue
            return _adopt(ledger, conn, root, view, row)
    return None


def _adopt(ledger, conn, root, view, row):
    nid, attempt_id, candidate = row['node'], row['attempt'], row['candidate']
    record = view['nodes'].get(nid)
    if (record is None or record['phase'] != 'running' or record['attempt'] != attempt_id or record['generation'] != row['generation']
            or row['internal_revision'] not in record.get('valid_internal_revisions', [view['internal_revision']])):
        plans.emit(ledger, conn, view['root'], 'node.result_retained', {
            'plan': namespaces.parse(view['selector'])[0], 'revision': view['contract_revision'], 'internal_revision': row['internal_revision'],
            'node': nid, 'generation': row['generation'], 'attempt': attempt_id, 'candidate': candidate, 'contract_sha': view['contract_sha'],
            'grants_delivery': False, 'adopted_after_crash': True,
            'reason': 'Managed candidate saved before the controller was lost; the node generation moved since, so it is retained, not published'})
        return {'node': nid, 'state': 'retained', 'attempt': attempt_id, 'adopted_after_crash': True, **candidate}
    phases = set(row['phases'])
    held = 'paused' if 'paused' in phases else 'stop_requested' if 'stop_requested' in phases else 'pause_requested' if 'pause_requested' in phases else None
    if held:
        _event(ledger, conn, view, nid, 'node.held', reason='Managed candidate adopted after a crash; the attempt was asked to ' + held.replace('_', ' '),
               classification='executor_' + held, candidate=candidate, adopted_after_crash=True)
        return {'node': nid, 'state': 'held', 'executor_state': held, 'candidate': candidate, 'adopted_after_crash': True}
    try:
        body = json.loads(Snapshots(ledger.state_root).read_blob(candidate['receipt']))
    except ValueError:
        body = {}
    if not _publication_current(view, view, nid):
        _retain(ledger, conn, view, nid, 'Managed candidate adopted after a crash while its inputs are held', candidate=candidate, attempt=attempt_id)
        return {'node': nid, 'state': 'retained', 'adopted_after_crash': True, **candidate}
    if isinstance(body, dict) and body.get('partial') is True:
        exhausted = _rounds_exhausted(ledger, conn, view, nid, candidate, body)
        if exhausted: return dict(exhausted, adopted_after_crash=True)
        _retain(ledger, conn, view, nid, 'Partial candidate: work remains after the safe point', candidate=candidate, attempt=attempt_id)
        _continue(ledger, conn, view, nid, candidate, attempt_id, body.get('continuation'))
        return {'node': nid, 'state': 'continuing', 'generation': record['generation'] + 1, 'resume_artifact': candidate['artifact'],
                'continues_attempt': attempt_id, 'adopted_after_crash': True}
    progress = progress_track.read(ledger, root['selector'], nid)
    progress_status = progress['checkpoint']['status'] if progress else 'unknown'
    if progress_status in ('blocked', 'waiting'):
        _event(ledger, conn, view, nid, 'node.held', reason=progress['checkpoint']['reason'], classification='progress_' + progress_status,
               candidate=candidate, adopted_after_crash=True)
        return {'node': nid, 'state': 'held' if progress_status == 'blocked' else 'waiting', 'progress': progress_status, 'adopted_after_crash': True}
    gated = _knowledge_gate(ledger, conn, view, nid, candidate, attempt_id)                   # 2.4-B: a rebuilt candidate is rechecked too
    if gated: return dict(gated, adopted_after_crash=True)
    from .retention import pin_evidence
    pin_evidence(ledger, root['selector'], candidate['artifact'])
    _event(ledger, conn, view, nid, 'node.produced', progress_status=progress_status, adopted_attempt=attempt_id, adopted_after_crash=True, **candidate)
    return {'node': nid, 'state': 'produced', 'adopted_after_crash': True, **candidate}


# ---- 2.3-B (L1): cleanup before takeover --------------------------------------------------------------------------------------------
# RECOVERED: the attempt was settled by recovery, not by its own controller: the controller died (reconcile: supervisor_interrupted), or
# recovery terminated its tree / found its Job closed after a stop or cap plus grace (stopped_by_recovery, job_closed). That controller can
# no longer publish it. Review F2: only a lost owner WITHOUT any stop request, passed cap or passed deadline is "interrupted" (the one
# policy replay); a stop, cap or deadline ends HELD, exactly as a healthy controller that honours it.
RECOVERED = ('supervisor_interrupted', 'stopped_by_recovery', 'job_closed')


def _row_json(row, key):
    try:
        value = json.loads(row[key]) if row[key] else None
    except (ValueError, TypeError):
        value = None
    return value if isinstance(value, dict) else {}


def _leases_after(ledger, control, attempt_id, held):
    """DEV31-C: what the claims of an attempt become when its engine step ends, read from the ledger (not from flags the step set: a
    Ctrl+C, a SystemExit or a busy ledger inside the error handler skipped them; independent review of 1665f2f F1/F2):
    * settled, or never launched (no identity recorded): released;
    * launched and unsettled with a worker pid: kept for that worker while it may live (rebind), released once its death is confirmed;
    * launched and unsettled with no usable pid: kept until the ledger shows the attempt settled (Codex review of 48a938b P2);
    * the ledger cannot be read: kept the same way (never freed on doubt)."""
    from .. import resource_lease
    try:
        row = control.attempt(attempt_id)
        launched, settled = row['identity'] is not None, row['status'] == 'settled'
    except BaseException:
        resource_lease.node_bind_attempt(ledger.state_root, held, attempt_id); return
    if (settled and _row_json(row, 'result').get('tree_stopped') is True) or not launched:
        resource_lease.node_release(ledger.state_root, held); return
    recorded = _row_json(row, 'identity')
    if resource_lease.launch_unidentified(recorded):
        resource_lease.node_bind_attempt(ledger.state_root, held, attempt_id); return
    worker = resource_lease.worker_identity(recorded, scoped=True)
    if not (worker and resource_lease.node_rebind(ledger.state_root, held, worker)):
        resource_lease.node_release(ledger.state_root, held)          # its worker's death is confirmed


def _lost(row):
    """Can the attempt's own controller no longer settle or publish it? True when recovery settled it, or when its recorded controller
    is dead (creation-time identity; another host or an unreadable identity is NOT dead)."""
    if _row_json(row, 'result').get('reason') in ('stopped_by_recovery', 'job_closed'):
        return True
    from ..process_core import probe
    return probe(_row_json(row, 'identity').get('supervisor')) == 'dead'


def _trigger(ledger, conn, row):
    """Review F2: the stop or cap that applied to this attempt before recovery settled it, or None. A recorded escalation trigger, a
    cancel/stop request of its execution, its recorded Supervisor cap or its execution deadline passed by the settlement time. The
    settlement time is an upper bound of the controller's death, so a cap that may have passed after it is counted (held, never a guess
    that leads to a replay)."""
    body, token = _row_json(row, 'result'), _row_json(row, 'identity')
    if body.get('trigger'): return body['trigger']
    execution = conn.execute('SELECT cancel_requested FROM executions WHERE task_id=?', (row['task_id'],)).fetchone()
    if execution and execution['cancel_requested']: return 'stop_requested'
    import datetime as dt
    try:
        settled = dt.datetime.fromisoformat(row['updated_at'])
        if token.get('started_at') and type(token.get('timeout')) in (int, float):
            if dt.datetime.fromisoformat(token['started_at']) + dt.timedelta(seconds=token['timeout']) <= settled: return 'execution_cap'
        from ..budget_core import current
        if dt.datetime.fromisoformat(current(conn, ledger._task(conn, row['task_id']))['deadline']) <= settled: return 'deadline'
    except (ValueError, TypeError, KeyError, LedgerError):
        return 'unknown_time'                                   # cannot place it in time: never treated as trigger-free
    return None


def _classify(body, trigger=None):
    exit_code = body.get('exit_code')
    if body.get('reason') == 'supervisor_interrupted' and trigger is None: return 'interrupted'
    if body.get('reason') is not None: return 'stopped'
    if isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code != 0: return 'failed'
    return 'result_unknown'


def _replay_decision(ledger, conn, view, nid, attempt_id):
    """Q1: the shared v1 policy recovery_core.decide(class 'interrupted') = replay once, then ask. The count is rebuilt from the
    recovery records already written for this node (never reset), and a replay must fit the remaining root budget (never extended)."""
    from .. import recovery_core
    signature = recovery_core.signature(nid, 'interrupted', nid)
    prior = None
    for row in conn.execute("SELECT payload FROM events WHERE task_id=? AND kind IN ('node.held','node.resumed') AND json_extract(payload,'$.node')=? "
                            "ORDER BY seq", (view['root'], nid)):
        record = json.loads(row['payload']).get('recovery')
        if isinstance(record, dict) and record.get('signature') == signature: prior = record
    durable = {'failures': {signature: {k: v for k, v in prior.items() if k not in ('signature', 'progress')}}} if prior else {}
    action, record = recovery_core.decide(durable, nid, 'interrupted', nid, 'attempt ' + attempt_id + ' lost its controller; cleanup confirmed')
    return action, record, next(item for item in view['definition']['nodes'] if item['id'] == nid)


def _takeover(ledger, selector, nid, attempt_id, generation):
    """M1/M2: the node's attempt is settled with its process tree confirmed stopped and its controller can no longer publish it. Hold
    the node at its generation with the cleanup evidence. Only an interrupted attempt (lost owner, no stop/cap/deadline trigger) gets the
    shared policy: replay once inside the existing root budget -> node.resumed, budget_reset False; then hold for a decision. While the
    node's inputs are held the attempt is still released as node.result_retained (review F5, as the live-controller path does), once.
    Nothing is written when another caller already moved the node or the cleanup is not confirmed. Returns a summary or None."""
    from . import managed_executor
    with ledger.transaction(write=True) as conn:
        root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        record = view['nodes'].get(nid)
        if record is None or record['phase'] != 'running' or record['attempt'] != attempt_id or record['generation'] != generation:
            return None
        row = dict(conn.execute('SELECT * FROM attempts WHERE id=?', (attempt_id,)).fetchone())
        cleanup = managed_executor.cleanup_view(row)
        if row['status'] != 'settled' or cleanup['cleanup'] == 'pending':
            return None
        body = _row_json(row, 'result')
        trigger = _trigger(ledger, conn, row)
        receipt = Snapshots(ledger.state_root).blob(canonical({'kind': 'process-cleanup-receipt', 'attempt': attempt_id, 'status': row['status'],
            'charged': row['charged'], 'identity': _row_json(row, 'identity'), 'result': body}).encode())
        evidence = dict(attempt=attempt_id, cleanup=cleanup['cleanup'], cleanup_evidence=cleanup['evidence'], process_receipt=receipt,
                        **({'trigger': trigger} if trigger else {}))
        if not _publication_current(view, view, nid):
            if _classify(body, trigger) == 'result_unknown':
                # review N4: a successful process without a candidate may still be rebuilt (W37b point c) by a caller that can; a
                # retained record would make that candidate unadoptable for good. It is not released() either: nothing to write.
                return None
            if not conn.execute("SELECT 1 FROM events WHERE task_id=? AND kind='node.result_retained' AND json_extract(payload,'$.attempt')=?",
                                (view['root'], attempt_id)).fetchone():
                _retain(ledger, conn, view, nid, 'Cleanup confirmed while the node inputs are held; decided again once they are clear', **evidence)
            return {'node': nid, 'state': 'retained', 'attempt': attempt_id, 'cleanup': cleanup['cleanup']}
        kind = _classify(body, trigger)
        if kind != 'interrupted':
            why = ('it was asked to stop or ran past its cap (' + trigger + '); held exactly as a live controller holds a stop'
                   if trigger else 'held: repair or replan; nothing is replayed automatically')
            _event(ledger, conn, view, nid, 'node.held', classification='executor_' + kind, **evidence,
                   reason='Attempt ' + attempt_id + ' ended without a candidate (' + kind + '); its process tree is confirmed stopped; ' + why)
            return {'node': nid, 'state': 'held', 'classification': 'executor_' + kind, 'attempt': attempt_id, 'cleanup': cleanup['cleanup'],
                    **({'trigger': trigger} if trigger else {})}
        action, recovery, node = _replay_decision(ledger, conn, view, nid, attempt_id)
        remaining = ip.ceilings(ledger, conn, root)['remaining_calls']
        if action == 'replay' and remaining < node['budget_calls']:
            action, why = 'ask', 'the replay does not fit the remaining root call budget'
            # review F6: the stored record says what was decided - the last automatic attempt became a question
            recovery = dict(recovery, status='escalated', budget_refused=True,
                            attempts=recovery['attempts'][:-1] + [dict(recovery['attempts'][-1], action='ask')])
        else:
            why = ('replayed once under the shared recovery policy (interrupted: replay x1)' if action == 'replay'
                   else 'interrupted again after the automatic replay: held for a decision (the policy asks)')
        _event(ledger, conn, view, nid, 'node.held', classification='executor_interrupted', decision=action, recovery=recovery, **evidence,
               reason='Attempt ' + attempt_id + ' lost its controller; its process tree is confirmed stopped (' + str(body.get('reason')) + '); ' + why)
        if action != 'replay':
            return {'node': nid, 'state': 'held', 'classification': 'executor_interrupted', 'decision': action, 'attempt': attempt_id}
        _event(ledger, conn, view, nid, 'node.resumed', continues_attempt=attempt_id, recovery=recovery, budget_reset=False,
               reason='interrupted attempt with confirmed cleanup: a new attempt takes over inside the same root budget')
        return {'node': nid, 'state': 'resumed', 'generation': generation + 1, 'continues_attempt': attempt_id, 'decision': action}


def reconcile_orphans(ledger, selector, executor=None, *, control=None):
    """M1 (2.3-B, L1): the sweep at the start of `step`/`run_batch`. For every node whose current attempt is unsettled (running or held) or
    settled while the node still shows it running:
      * reserved / no contained launch identity / controller on another host -> reported `cleanup: pending`, nothing written;
      * controller alive and no stop/cap trigger due -> left alone (it is still the owner; silence is not a reason);
      * otherwise reconciled by the attempt's own declared executor (`recover` of the managed journal) or, for a journal-less Supervisor
        attempt, by the Supervisor (process tree only); a hung controller's tree is terminated only when escalation is due;
      * once settled with the tree confirmed stopped and the controller unable to publish -> `_takeover` (held, then policy replay).
    A managed candidate saved before the loss is left to adopt_managed (W37b). Returns one row per node it looked at."""
    from . import managed_executor
    from ..process_core import Supervisor, probe
    control = control or getattr(executor, 'control', None)
    if control is None:
        from ..control_core import Control
        control = Control(ledger)
    with ledger.transaction() as conn:
        if conn is None or not conn.execute("SELECT 1 FROM sqlite_master WHERE name='attempts'").fetchone(): return []
        root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        rows = []
        for nid, record in view['nodes'].items():
            if not record.get('attempt') or record['phase'] not in ('running', 'held'): continue
            row = conn.execute('SELECT * FROM attempts WHERE id=?', (record['attempt'],)).fetchone()
            if row is None or (record['phase'] == 'held' and row['status'] == 'settled'): continue
            rows.append((nid, record['phase'], record['generation'], dict(row)))
        if not rows: return []
        adoptable = {r['attempt'] for r in managed_executor.adoptable(ledger, conn, root['task_id'])}
    report = []
    for nid, phase, generation, row in rows:
        entry = {'node': nid, 'attempt': row['id'], 'generation': generation}
        if row['status'] in ('running', 'unknown'):
            token = _row_json(row, 'identity')
            if not token.get('job_contained'):
                report.append(dict(entry, cleanup='pending', reason='no contained launch identity: this executor cannot be reconciled automatically')); continue
            owner = probe(token.get('supervisor'))
            if owner == 'unknown':
                report.append(dict(entry, cleanup='pending', reason='the controller state cannot be observed from this host')); continue
            due = Supervisor(control).escalation(row['id']) if owner == 'alive' else {'due': True}
            if not due['due']:
                report.append(dict(entry, cleanup='pending', reason='its controller is alive and still owns it: ' + due.get('reason', 'escalation not due'))); continue
            try:
                history = managed_executor.ManagedExecutor(ledger, initialize=False)._history(row['id'])
                if any(p['phase'] == 'prepared' for p in history):
                    adapter = executor if isinstance(executor, managed_executor.ManagedExecutor) else managed_executor.ManagedExecutor(ledger, initialize=False)
                    executors.Dispatcher().send(adapter, 'recover', row['id'])
                else:
                    managed_executor.recover_contained(control, row['id'])
            except LedgerError as error:
                report.append(dict(entry, cleanup='pending', reason=str(error)[:300])); continue
            row = control.attempt(row['id'])
            if row['status'] != 'settled':
                report.append(dict(entry, cleanup='pending', reason='reconciliation could not confirm the process tree stopped')); continue
        elif row['status'] != 'settled':
            report.append(dict(entry, cleanup='pending', reason='reserved without a recorded launch: in flight or manual reconciliation')); continue
        if phase != 'running':
            report.append(dict(entry, cleanup=managed_executor.cleanup_view(row)['cleanup'], reason='held node: its attempt is now settled')); continue
        if row['id'] in adoptable or not _lost(row):
            continue                                           # a saved candidate is adopted by adopt_managed; a live controller still publishes
        history = managed_executor.ManagedExecutor(ledger, initialize=False)._history(row['id'])
        if (any(p['phase'] == 'prepared' for p in history) and not any(p['phase'] == 'candidate' for p in history)
                and isinstance(executor, managed_executor.ManagedExecutor) and executor.native is not None
                and _classify(_row_json(row, 'result')) == 'result_unknown'):
            executors.Dispatcher().send(executor, 'recover', row['id'])   # W37b (c): a successful process may still rebuild its candidate
            with ledger.transaction() as conn:
                root, _, _ = ip.context(ledger, conn, selector, 'sequential-engine')
                if row['id'] in {r['attempt'] for r in managed_executor.adoptable(ledger, conn, root['task_id'])}: continue
        taken = _takeover(ledger, selector, nid, row['id'], generation)
        report.append(dict(entry, **(taken or {'cleanup': managed_executor.cleanup_view(row)['cleanup'], 'state': 'waiting',
                                                'reason': 'not taken over now (inputs held, node moved or cleanup unconfirmed)'})))
    return report


# ---- 2.4-C: the execution-mode record (opt-in root capability `execution-mode`; roots without it never reach these) -------------

def _mode_fields(mode):
    from . import execution_mode
    return execution_mode.record_fields(mode)


def _record_mode(ledger, view, nid, mode, **extra):
    """Persist one mode decision as `workflow.mode` (class B, plan-ns roots only). The same decision (same node, same inputs_sha) is
    written once: repeated waits with nothing changed do not grow the ledger."""
    payload = {'plan': namespaces.parse(view['selector'])[0], 'revision': view['contract_revision'], 'internal_revision': view['internal_revision'],
               'node': nid, 'generation': view['nodes'][nid]['generation'] if nid in view['nodes'] else None,
               'inputs': mode['inputs'], **_mode_fields(mode), **({'assumptions': mode['assumptions']} if mode.get('assumptions') else {}), **extra}
    with ledger.transaction(write=True) as conn:
        last = conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='workflow.mode' AND json_extract(payload,'$.node') IS ? "
                            "ORDER BY seq DESC LIMIT 1", (view['root'], nid)).fetchone()
        if not extra and last and json.loads(last['payload']).get('mode_inputs_sha') == mode['inputs_sha']: return False
        plans.emit(ledger, conn, view['root'], 'workflow.mode', payload)
    return True


def _wait(ledger, view, nid, mode, swept):
    """A wait (or a second slot not worth filling) is recorded, not only returned; then the caller gets `waiting` as before."""
    from . import execution_mode
    mode = mode or execution_mode.idle(view)
    _record_mode(ledger, view, nid, mode)
    from . import review_dispatch
    return {**({'node': nid} if nid else {}), **(review_dispatch.held_note(ledger, view['selector'], nid) if nid else {}),
            'state': 'waiting', 'internal_revision': view['internal_revision'], 'mode': mode['mode'],
            'reasons': mode['reasons'], **({'recommendation': mode['recommendation']} if mode.get('recommendation') else {}),
            **({'reconciled': swept} if swept else {})}


def _choose(ledger, view, item, executor, slots, ctx, peer_hint):
    from . import execution_mode
    with ledger.transaction() as conn:
        facts = execution_mode.facts(ledger, conn, view, item['id'])
    definitions = {node['id']: node for node in view['definition']['nodes']}
    others = [active for active in view['active_nodes'] if active['node'] != item['id']]
    if peer_hint: peer, filling = definitions[peer_hint['id']], peer_hint['filling']
    elif others: peer, filling = definitions.get(others[0]['node']), True
    else: peer, filling = None, False
    return execution_mode.choose(item, view, slots=slots, declaration=getattr(executor, 'declaration', None), ceilings=ctx,
                                 previous=facts['previous'], handover=facts['handover'], peer=peer, filling=filling, capacity=facts['capacity'])


def _batch_choice(ledger, view, choices, executor, slots):
    """run_batch: ONE choice per batch - is the second ready node worth the second slot? (choices, peers, skipped record)."""
    from . import execution_mode
    if len(choices) < 2: return choices, {}, None
    first, second = choices[0]['id'], choices[1]['id']
    definitions = {node['id']: node for node in view['definition']['nodes']}
    with ledger.transaction() as conn:
        root, _, _ = ip.context(ledger, conn, view['selector'], 'sequential-engine')
        ctx = ip.ceilings(ledger, conn, root)
        facts = execution_mode.facts(ledger, conn, view, second)
    decision = execution_mode.choose(definitions[second], view, slots=slots, declaration=getattr(executor, 'declaration', None), ceilings=ctx,
                                     previous=facts['previous'], handover=facts['handover'], peer=definitions[first], filling=True,
                                     capacity=facts['capacity'])
    if execution_mode.fills(decision):
        return choices, {first: {'id': second, 'filling': False}, second: {'id': first, 'filling': True}}, None
    return choices[:1], {}, _wait(ledger, view, second, decision, None)


def _correct_overlap(ledger, selector, view, peers, marker):
    """Review C-R12: a node.started that says overlap beside a partner which never started in this batch is corrected by a later
    workflow.mode record (`corrects` = that attempt): run_now, partner_skipped. node.started itself is never rewritten."""
    from . import execution_mode
    with ledger.transaction() as conn:
        started = {json.loads(r['payload'])['node']: json.loads(r['payload']) for r in conn.execute(
            "SELECT payload FROM events WHERE task_id=? AND kind='node.started' AND seq>? ORDER BY seq", (view['root'], marker))}
    for nid, hint in peers.items():
        mine = started.get(nid)
        if not mine or hint['id'] in started or mine.get('mode') not in ('overlap', 'continue_worker'): continue
        reasons = ['partner_skipped:' + hint['id']]
        inputs = {'node': nid, 'attempt': mine['attempt'], 'partner': hint['id'], 'recorded_mode': mine.get('mode')}
        mode = mine['mode'] if mine.get('mode') == 'continue_worker' else 'run_now'
        decision = {'mode': mode, 'reasons': reasons, 'inputs': inputs, 'session': mine.get('session') or execution_mode.session(None),
                    'context': mine.get('context') or {'restored_from': []}}
        decision['inputs_sha'] = content_hash(dict(inputs, mode=mode, reasons=reasons))
        _record_mode(ledger, view, nid, decision, corrects=mine['attempt'])


def _tool_choices(ledger, view, checker, target=None, contract=None):
    """Produced, unchecked, unblocked nodes whose mandatory checks need no model -> (runnable [(node, decision)], waiting [(node, decision)]).
    Nothing on a stale internal definition (review C-R10). A node whose automatic tries ended in an error TOOLS_TRIES times is left to
    `engine verify` (review C-R08)."""
    if checker is None or not view['definition'] or view['definition_contract_sha'] != view['contract_sha']: return [], []
    from . import execution_mode
    with ledger.transaction() as conn:
        if contract is None: contract = ip.context(ledger, conn, view['selector'], 'sequential-engine')[1]
        from . import review_dispatch
        errors, closed = {}, review_dispatch.released_seq(conn, view['root'])
        for row in conn.execute("SELECT seq,payload FROM events WHERE task_id=? AND kind='workflow.mode' AND json_extract(payload,'$.phase')='released' "
                                "AND json_extract(payload,'$.result') IN ('error','held')", (view['root'],)):     # 2.5-B: a held check is not tried again by itself
            payload = json.loads(row['payload'])
            if row['seq'] <= closed.get(payload['node'], 0): continue      # a recorded release decided it may run again
            key = (payload['node'], payload['generation'], (payload.get('inputs') or {}).get('artifact'))
            errors[key] = errors.get(key, 0) + 1
    runnable, waiting = [], []
    for node in view['definition']['nodes']:
        nid, record = node['id'], view['nodes'][node['id']]
        if target is not None and nid != target: continue
        if (record.get('state') != 'produced' or record['phase'] != 'complete' or record.get('verification_receipt')
                or _input_blocks(view, nid)): continue
        decision = execution_mode.choose(node, view, slots=1, checker=checker, check_types=execution_mode.check_types(contract, node),
                                         tries=errors.get((nid, record['generation'], record.get('artifact')), 0))
        (runnable if decision['mode'] == 'tools' else waiting).append((nid, decision))
    return runnable, waiting


def _pick_tools(ledger, view, checker, choices):
    """At most two tools runs per batch, independent of each other and of the batch's worker choices (review C-R04)."""
    from . import execution_mode
    definitions = {node['id']: node for node in (view['definition'] or {}).get('nodes', [])}
    picked = []
    for nid, _ in _tool_choices(ledger, view, checker)[0]:
        others = [definitions[c['id']] for c in choices] + [definitions[n] for n in picked]
        if len(picked) < 2 and not any(execution_mode.conflicts(definitions[nid], other) for other in others): picked.append(nid)
    return picked


def _claim_tools(ledger, selector, nid, decision, checker):
    """The fence of one tools run (review C-R03): inside one write transaction the node is re-read (same generation and artifact, still
    unchecked), the choice is made again against what runs now (active workers, open claims), and the claim is written. A second caller
    sees the claim and gets tools_in_progress. Returns (claim id, None) or (None, reasons)."""
    import datetime as dt
    import uuid
    from ..ledger import utcnow
    from . import execution_mode
    with ledger.transaction(write=True) as conn:
        root, contract, _ = ip.context(ledger, conn, selector, 'sequential-engine')
        current = state(ledger, root['selector'], conn)
        record = current['nodes'].get(nid)
        if (not record or record.get('state') != 'produced' or record['phase'] != 'complete' or record.get('verification_receipt')
                or record['generation'] != decision['inputs']['generation'] or record.get('artifact') != decision['inputs']['artifact']):
            return None, ['node_moved_or_checked']
        node = next(n for n in current['definition']['nodes'] if n['id'] == nid)
        again = execution_mode.choose(node, current, slots=1, checker=checker, check_types=decision['inputs']['check_types'],
                                      tries=decision['inputs']['tries'])
        if again['mode'] != 'tools': return None, again['reasons']
        claim = 'TOOLS-' + uuid.uuid4().hex
        expires = (dt.datetime.fromisoformat(utcnow()) + dt.timedelta(seconds=2 * node['execution_cap_seconds'] + 60)).isoformat()
        plans.emit(ledger, conn, current['root'], 'workflow.mode', {
            'plan': namespaces.parse(current['selector'])[0], 'revision': current['contract_revision'], 'internal_revision': current['internal_revision'],
            'node': nid, 'generation': record['generation'], 'inputs': again['inputs'], **_mode_fields(again), 'phase': 'claimed', 'claim': claim,
            'expires': expires})
    return claim, None


def _release_tools(ledger, view, nid, decision, claim, result, error=None):
    _record_mode(ledger, view, nid, decision, phase='released', claim=claim, result=result, **({'error': str(error)[:500]} if error else {}))


def _tools(ledger, root, contract, view, checker, target):
    """Run the model-free checks of one produced node (engine.verify with the connected checker): no child task, no Control attempt,
    one checker body per claim. Returns (result, None) when a run happened, else (None, the first (node, wait decision) or None)."""
    from . import execution_mode
    runnable, waiting = _tool_choices(ledger, view, checker, target, contract)
    for nid, decision in runnable:
        claim, why = _claim_tools(ledger, root['selector'], nid, decision, checker)
        if claim is None:
            waiting.insert(0, (nid, execution_mode.rewrite(decision, 'wait', why)))
            continue
        try:
            body = verify(ledger, root['selector'], nid, checker, door='engine.step-checks')
        except Exception as error:                     # review C-R09: a checker failure is a released try, never a lost batch
            _release_tools(ledger, view, nid, decision, claim, 'error', error)
            from . import review_dispatch
            return {'node': nid, 'state': 'waiting', 'mode': 'tools', 'reason': str(error)[:500], **review_dispatch.held_note(ledger, root['selector'], nid)}, None
        if body.get('status') in ('pending', 'held', 'late'):                   # another run of the same request owns the outcome (2.5-B): the next node goes on
            _release_tools(ledger, view, nid, decision, claim, body['status'])
            waiting.insert(0, (nid, execution_mode.rewrite(decision, 'wait', [str(body.get('reason') or body['status'])[:300]])))
            continue
        _release_tools(ledger, view, nid, decision, claim, body['result'])
        return {'node': nid, 'state': 'verified' if body['result'] == 'pass' else 'produced', 'mode': 'tools', 'verification': body['result']}, None
    return None, (waiting[0] if waiting else None)


def _session(ledger, control, executor, receipt_body, observed, item):
    """node.produced `session` for an adapter that DECLARES resume_session (review C-R06): the id this attempt launched with (Control
    identity), the id its receipt returns, the id the PREVIOUS attempt of the same node chain launched with (item['continues']) and its
    pin. Nothing for every other adapter (session reuse is never claimed)."""
    from . import execution_mode
    declaration = getattr(executor, 'declaration', None)
    if declaration is None or not declaration.supports(execution_mode.SESSION_CAPABILITY): return {}
    launched = _row_json(observed, 'identity').get('session_id') if observed else None
    returned = receipt_body.get('session_id') if isinstance(receipt_body, dict) else None
    previous = None
    if item.get('continues'):
        try:
            row = control.attempt(item['continues'])
            pin = ledger.task(row['task_id'], full=True)['handoff'].get('owned_execution') or {}
            previous = {'session_id': _row_json(row, 'identity').get('session_id'),
                        'pin': {'provider': pin.get('provider'), 'model': pin.get('model'), 'role': (item.get('executor') or {}).get('role')}}
        except (LedgerError, KeyError, TypeError):
            previous = None
    pin = item.get('executor') or {}
    return {'session': execution_mode.session(declaration, launched, returned, previous=previous, pin=pin, role=pin.get('role', 'worker'))}


def _step(ledger, selector, executor, *, control=None, slots=1, _target=None, _swept=False, checker=None, _peer=None):
    from . import answer_effects
    answer_effects.reconcile(ledger, selector)
    control = control or getattr(executor, 'control', None)
    if (control is None or control.ledger.project_id != ledger.project_id
            or Path(control.ledger.state_root).resolve() != Path(ledger.state_root).resolve()):
        raise LedgerError('A connected executor Control for this project/state root is required.')
    if slots==2:
        declaration=getattr(executor,'declaration',None)
        if declaration is None or not declaration.supports('isolate'):
            raise LedgerError('Parallel execution requires a declared isolate capability.')
    swept = [] if _swept else [row for row in reconcile_orphans(ledger, selector, executor, control=control) if row.get('state')]
    retained = publish_retained(ledger, selector,node=_target)
    if retained: return retained
    with ledger.transaction() as conn:
        root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        choices = _ready(view,slots)
        ctx = ip.ceilings(ledger, conn, root)
    if 'execution-mode' in view['capabilities']:
        tools, tool_wait = _tools(ledger, root, contract, view, checker, _target)   # 2.4-C: model-free checks of a produced node first
        if tools is not None: return tools
        if _target is not None and checker is not None and not any(choice['id'] == _target for choice in choices):
            # the tools slot of a batch: nothing recorded under a node that waits for no worker (review C-R12d)
            if tool_wait: return _wait(ledger, view, tool_wait[0], tool_wait[1], swept)
            return {'node': _target, 'state': 'waiting', 'mode': 'tools', 'reasons': ['nothing_to_check'], 'internal_revision': view['internal_revision']}
        if not choices:
            if tool_wait: return _wait(ledger, view, tool_wait[0], tool_wait[1], swept)
            if _target is not None: return {'node': _target, 'state': 'waiting', 'internal_revision': view['internal_revision']}
            return _wait(ledger, view, None, None, swept)
    if not choices:
        action = next_action(ledger, selector)
        return {'state': action['state'], 'reason': action['reason'], 'next_action': action,
                'internal_revision': view['internal_revision'], **({'reconciled': swept} if swept else {})}
    if view['definition_contract_sha'] != sha:
        raise LedgerError('Revise the internal plan against the current approved contract before dispatch.')
    if _target is not None:
        choices=[choice for choice in choices if choice['id']==_target]
        if not choices:return {'node':_target,'state':'waiting','internal_revision':view['internal_revision']}
    nid = choices[0]['id']
    item = copy.deepcopy(next(node for node in view['definition']['nodes'] if node['id'] == nid))
    if getattr(executor, 'requires_pin', False) and 'executor' not in item:
        raise LedgerError('This node has no pinned executor role/provider/model.')
    definitions = {node['id']: node for node in view['definition']['nodes']}
    inputs = {edge['node']: {**{key: view['nodes'][edge['node']][key] for key in ('artifact', 'state', 'generation')},
                            'write': definitions[edge['node']]['write'], 'receipt': view['nodes'][edge['node']]['receipt']}
              for edge in item['depends']}
    item['input_artifacts'] = inputs
    held = _inputs_changed(ledger, root['selector'], nid, inputs)              # 2.4-B: an input built on changed knowledge holds the node
    if held: return held
    if view['nodes'][nid].get('resume_artifact'):
        item['resume_artifact'] = view['nodes'][nid]['resume_artifact']; item['continues'] = view['nodes'][nid].get('continues')
    mode = None
    if 'execution-mode' in view['capabilities']:
        mode = _choose(ledger, view, item, executor, slots, ctx, _peer)
        if mode['mode'] == 'wait' or (mode['mode'] == 'run_now' and mode['inputs'].get('filling')):
            return _wait(ledger, view, nid, mode, swept)                     # a wait, or a second slot not worth filling, is recorded
    action = {'kind': 'decision', 'q': 'Q2', 'nodes': [nid], 'eligible': True}
    if mode: action.update(mode=mode['mode'], mode_reasons=mode['reasons'], inputs_sha=mode['inputs_sha'])
    ip.decide(ledger, root, contract, sha, action, ctx, 'onecrew.engine', key=('mode-' + mode['inputs_sha'][:48]) if mode else None)
    pin = item.get('executor', {})
    task = submit(ledger, item['goal'], f'wf:{root["task_id"]}:{nid}:g{view["nodes"][nid]["generation"]}',
                  plan_selector=root['selector'], plan_revision=root['approved']['revision'],
                  max_calls=item['budget_calls'], max_seconds=int(item['execution_cap_seconds']),
                  **({key: pin[key] for key in ('provider', 'model')} if pin else {}))
    execution = control.configure(task['id'], task['revision'], {'mode': 'common-workflow-node', 'node': nid})

    # R13 P1-S: the engine itself captures the node's source when it admits the attempt; that capture, recorded in node.started, is the
    # ONE baseline the candidate verifier judges paths outside the write scope against. The executor receives it as `source_snapshot`.
    source, source_error = _source_capture(ledger, item)
    if source: item['source_snapshot'] = source
    # 2.4-A: a node with `sources` reads the project by request on the whole working tree pinned here (its chain keeps it); None otherwise
    source_tree = source_tools.pin(ledger, root['selector'], item)
    if source_tree: item['source_tree'] = source_tools.identity(source_tree)
    admitted = []

    def reserve(conn, attempt):
        current = state(ledger, root['selector'], conn)
        if (not _publication_current(current, view, nid)
                or nid not in {choice['id'] for choice in _ready(current,slots)}):
            raise LedgerError('The root slot or internal node changed before admission.')
        _event(ledger, conn, current, nid, 'node.started', attempt=attempt['id'], child=task['id'],
               early_dependencies=eligible(current, nid).get('early_dependencies', []), inputs=inputs,
               source=source, **({'source_error': source_error} if source_error else {}), **({'source_tree': source_tree} if source_tree else {}),
               **(_mode_fields(mode) if mode else {}))
        admitted.append(attempt['id'])

    # DEV31-C (#32): a `resources` label the user declared in the MACHINE lease store is claimed (exclusive) for this attempt before it is
    # admitted, so another plan / session / state root on the machine cannot run on the same resource. Undeclared labels (and no declared
    # resource at all) change nothing. Waiting is surfaced as a capacity wait; the next step retries the same claim (id derived, token
    # kept in the state root). The engine process is the liveness signal; release is explicit (below), a dead one is freed by reconcile.
    from .. import resource_lease
    leased = resource_lease.node_claim(ledger.state_root, f'{root["task_id"]}:{nid}:g{view["nodes"][nid]["generation"]}', item.get('resources') or [],
                                       session=f'{nid}@{task["id"]}', plan=namespaces.parse(root['selector'])[0],
                                       ttl=max(int(item['execution_cap_seconds']) + 300, 600),
                                       project_id=ledger.project_id, project=ledger.project_path,
                                       attempt_ref={'state_root': str(ledger.state_root), 'task_id': task['id'], 'unit': 'task:' + nid,
                                                    'root': root['task_id'], 'selector': root['selector'], 'node': nid,
                                                    'node_generation': view['nodes'][nid]['generation']})
    if leased and leased['status'] == 'waiting':
        from ..control_core import CapacityWait
        if mode is None: raise CapacityWait(leased['reason'])
        from . import execution_mode
        return _wait(ledger, view, nid, execution_mode.rewrite(mode, 'wait', ['capacity_full: ' + leased['reason'][:400]]), swept)
    held_leases = leased['held'] if leased else []
    try:
        attempt = control.reserve(task['id'], execution['revision'], 'node-run', {'unit': 'task:' + nid, 'stage': nid}, on_reserved=reserve)
    except LedgerError as error:
        resource_lease.node_release(ledger.state_root, held_leases)
        from ..control_core import CapacityWait
        if mode is None or not isinstance(error, CapacityWait): raise
        from . import execution_mode
        return _wait(ledger, view, nid, execution_mode.rewrite(mode, 'wait', ['capacity_full: ' + str(error)[:200]]), swept)
    except BaseException:
        resource_lease.node_release(ledger.state_root, held_leases); raise
    if attempt['id'] not in admitted:
        resource_lease.node_release(ledger.state_root, held_leases)
        # T15c E8 / T08a: Control.reserve is idempotent per key, so a concurrent caller that read the node as ready before this node's
        # node.started was committed receives the attempt ANOTHER caller admitted (possibly already running). It must never be dispatched
        # a second time: one attempt has exactly one executor body; the owner of the attempt (or reconciliation) settles it.
        return {'node': nid, 'state': 'waiting', 'attempt': attempt['id'], 'attempt_status': attempt['status'],
                'reason': 'Attempt already admitted by another caller; one executor body per attempt, reconcile instead of re-running.'}
    executor_completed = False
    try:
        if held_leases:
            leases = resource_lease.Leases()
            for name, claim, token in held_leases:
                leases.bind_attempt(name, claim, token, attempt['id'], starting_generation=attempt['generation'])
        if hasattr(executor, 'declaration'):
            produced = executors.Dispatcher().send(executor, 'start', ledger, control, task, item, attempt)
        else:
            produced = executor(ledger, control, task, item, attempt)
        observed = control.attempt(attempt['id'])
        if observed['status'] != 'settled':
            raise LedgerError('Executor did not settle its Control attempt; reconciliation is required.')
        if (not isinstance(produced, dict) or set(produced) != {'artifact', 'receipt'}
                or not isinstance(produced['artifact'], str) or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', produced['artifact'])):
            raise LedgerError('Executor must return artifact identity and durable receipt.')
        receipt_bytes = Snapshots(ledger.state_root).read_blob(produced['receipt'])
        try:
            receipt_body = json.loads(receipt_bytes)                 # a native-node-receipt; other executors may seal opaque receipts
        except ValueError:
            receipt_body = {}
        partial = isinstance(receipt_body, dict) and receipt_body.get('partial') is True
        if callable(getattr(executor,'state',None)):
            execution_state=executor.state(attempt['id'])
            if execution_state['state'] in ('paused','pause_requested','stopped','stop_requested','unknown'):
                with ledger.transaction(write=True) as conn:
                    current=state(ledger,root['selector'],conn)
                    if _publication_current(current,view,nid):
                        _event(ledger,conn,current,nid,'node.held',reason=execution_state.get('text',execution_state['state']),
                               classification='executor_'+execution_state['state'],candidate=produced)
                    else:
                        _retain(ledger,conn,view,nid,'Managed result held after root/input change',candidate=produced,attempt=attempt['id'])
                return {'node':nid,'state':'held','executor_state':execution_state['state'],'candidate':produced}
        executor_completed = True  # settled attempt and matching synchronous return, with no ambiguous executor state
        if partial:
            # W36 (T07b E16): the worker stopped at a safe point with work left: the candidate is kept, never published as the node's
            # result, and the node continues with a NEW attempt from it (generation + 1; spent budget stays spent).
            with ledger.transaction(write=True) as conn:
                current = state(ledger, root['selector'], conn)
                if not _publication_current(current, view, nid):
                    _retain(ledger, conn, view, nid, 'Root changed during execution', candidate=produced, attempt=attempt['id'])
                    return {'node': nid, 'state': 'retained', 'reason': 'Root changed; partial candidate retained', **produced}
                exhausted = _rounds_exhausted(ledger, conn, current, nid, produced, receipt_body)      # 2.4-A review A-R02
                if exhausted: return exhausted
                _retain(ledger, conn, current, nid, 'Partial candidate: work remains after the safe point', candidate=produced, attempt=attempt['id'])
                _continue(ledger, conn, current, nid, produced, attempt['id'], receipt_body.get('continuation'))
            return {'node': nid, 'state': 'continuing', 'generation': view['nodes'][nid]['generation'] + 1,
                    'resume_artifact': produced['artifact'], 'continues_attempt': attempt['id']}
        progress = progress_track.read(ledger, root['selector'], nid)
        progress_status = progress['checkpoint']['status'] if progress else 'unknown'
        if progress_status in ('blocked', 'waiting'):
            with ledger.transaction(write=True) as conn:
                current = state(ledger, root['selector'], conn)
                if _publication_current(current, view, nid):
                    _event(ledger, conn, current, nid, 'node.held', reason=progress['checkpoint']['reason'],
                           classification='progress_' + progress_status, candidate=produced)
                else:
                    _retain(ledger, conn, view, nid, 'Root changed during execution', candidate=produced, attempt=attempt['id'])
            return {'node': nid, 'state': 'held' if progress_status == 'blocked' else 'waiting', 'progress': progress_status}
    except Exception as error:
        observed = control.attempt(attempt['id'])
        failure = {'classification': 'unknown'}
        process_result = _row_json(observed, 'result')
        if observed['status'] == 'settled' and process_result.get('tree_stopped') is True:
            # Known Supervisor outcomes must reach the controller with their
            # actual cleanup proof. An exception alone still remains unknown.
            with ledger.transaction() as conn:
                trigger = _trigger(ledger, conn, observed)
            kind = _classify(process_result, trigger)
            if kind != 'result_unknown':
                failure = {'classification': 'executor_' + kind,
                           'process_receipt': Snapshots(ledger.state_root).blob(canonical(process_result).encode()),
                           'cleanup': 'confirmed', **({'trigger': trigger} if trigger else {})}
                if process_result.get('reason') in ('timeout', 'deadline'):
                    # A child's finite window may expire while the shared root
                    # still has time. That is not an exhausted root grant.
                    with ledger.transaction() as conn:
                        room = ip.ceilings(ledger, conn, root)
                    root_expired = room['remaining_seconds'] <= 0
                    failure['recovery_action'] = 'owner_decision' if root_expired else 'revise_node'
                    failure['cause'] = (f'Node {nid} reached its execution window ({process_result["reason"]}; '
                                        f'node cap {item["execution_cap_seconds"]} s). Supervisor confirmed the process tree stopped.')
                    failure['reason'] = failure['cause'] + ' ' + ('The root deadline is exhausted.' if root_expired else
                           'Review the retained evidence, then use engine revise to adjust the node within the remaining root grant; no automatic retry.')
                elif kind == 'failed':
                    failure['recovery_action'] = 'revise_node'
                    failure['cause'] = f'Worker exited with code {process_result.get("exit_code")}; Supervisor confirmed cleanup.'
                    failure['reason'] = failure['cause'] + ' Read the retained process receipt and stderr, correct the cause, then engine revise within the grant; no automatic retry.'
                    failure['exit_code'] = process_result.get('exit_code')
                    failure['stderr'] = process_result.get('stderr')
        lost = False
        if observed['status'] != 'settled':
            control.unknown(attempt['id'], str(error)[:1000])     # the lease is decided in `finally` from the ledger (_leases_after)
        elif _row_json(observed, 'result').get('reason') in RECOVERED:
            # 2.3-B: recovery settled this attempt while this controller was hung; whoever observes it first applies the same takeover.
            # Once taken over (or held by a sweep) this controller's outcome is late: retained below, never published, never a 2nd hold.
            lost = True
            taken = _takeover(ledger, root['selector'], nid, attempt['id'], view['nodes'][nid]['generation'])
            if taken: return dict(taken, reason=str(error)[:1000])
        with ledger.transaction(write=True) as conn:
            current = state(ledger, root['selector'], conn)
            if _publication_current(current, view, nid) and not lost:
                _event(ledger, conn, current, nid, 'node.held', **dict({'reason': str(error)[:1000]}, **failure))
            else:
                _retain(ledger, conn, view, nid, str(error)[:1000], attempt=attempt['id'])
        return {'node': nid, 'state': 'retained' if lost else 'held', 'reason': failure.get('reason', str(error))}
    finally:
        # whatever ended this step (a result, an Exception, Ctrl+C / SystemExit, a busy ledger inside the handler): the ledger decides
        if held_leases:
            if executor_completed:
                resource_lease.node_release(ledger.state_root, held_leases)
            else:
                _leases_after(ledger, control, attempt['id'], held_leases)
    with ledger.transaction(write=True) as conn:
        current = state(ledger, root['selector'], conn)
        mine = current['nodes'].get(nid) or {}
        if (mine.get('attempt') == attempt['id'] and mine.get('generation') == view['nodes'][nid]['generation']
                and mine.get('phase') != 'running'):
            # W37b: the saved candidate of this attempt was already adopted (adopt_managed) — never published twice
            return {'node': nid, 'state': mine.get('state') or mine.get('phase'), 'already_adopted': True, **produced}
        if not _publication_current(current, view, nid) or current['nodes'][nid]['attempt'] != attempt['id']:
            _retain(ledger, conn, view, nid, 'Root changed before artifact publication', candidate=produced, attempt=attempt['id'])
            return {'node': nid, 'state': 'retained', 'reason': 'Root changed; candidate delivery is refused', **produced}
        gated = _knowledge_gate(ledger, conn, current, nid, produced, attempt['id'])         # 2.4-B: never published as current on changed knowledge
        if gated: return gated
        from .retention import pin_evidence
        pin_evidence(ledger, root['selector'], produced['artifact'])
        _event(ledger, conn, current, nid, 'node.produced', progress_status=progress_status, **produced,
               **(_session(ledger, control, executor, receipt_body, observed, item) if mode else {}))
    _forecast(ledger, state(ledger, root['selector']), f'node-{nid}-g{view["nodes"][nid]["generation"]}-produced', 'Node produced an artifact; verification remains separate')
    return {'node': nid, 'state': 'produced', **produced}


def _operator_command(ledger, *args):
    """A pinned argv, never an automatically executed operator instruction."""
    exe = Path(sys.executable).parent / ('onecrew.exe' if sys.platform == 'win32' else 'onecrew')
    if exe.is_file(): prefix = [str(exe)]
    else:
        code = 'import sys;sys.path.insert(0,' + repr(str(Path(__file__).resolve().parents[2])) + ');from onecrew.console import main;raise SystemExit(main())'
        prefix = [sys.executable, '-I', '-X', 'utf8', '-c', code]
    return prefix + ['--project', str(ledger.project), '--state-root', str(ledger.state_root), *args]


def finding_gate(view):
    """The finding holds that stop delivery: a milestone finding whose prepared repair is under way does not, on a node that repair leaves as it is. It stays
    open (a verdict on the delivered tree closes it) and the node still takes no new work; its evidence is not touched by that repair."""
    covered = set(view.get('finding_covered') or ())
    gate = {}
    for nid, ids in (view.get('finding_blockers') or {}).items():
        left = [fid for fid in ids if fid not in covered]
        if left: gate[nid] = left
    return gate


SEALED = ('Hạn và số call của root được niêm phong từ lần duyệt đầu: amend chỉ có thể siết, không nới, và bản này không có lệnh gia hạn. '
          'Bằng chứng được giữ nguyên; phần việc còn lại cần một plan mới do chủ sở hữu duyệt.')


def _pending_holds(conn, root):
    rows = []
    for row in conn.execute("SELECT id,revision,payload FROM requests WHERE task_id=? AND state='pending' ORDER BY created_at,id", (root['task_id'],)):
        question = json.loads(row['payload'])
        if (question.get('action') or {}).get('type') == 'v2.workflow_hold':
            rows.append({'id': row['id'], 'revision': row['revision'], 'options': [o['id'] for o in question.get('options', [])],
                         'parameters': question['action'].get('parameters', {})})
    return rows


def _amend_chosen(conn, root, nid):
    """Did the owner answer this hold with amend_plan, on the revision still approved? Then the amendment is the next step, not another question."""
    for row in conn.execute("SELECT payload,answer FROM requests WHERE task_id=? AND state='answered'", (root['task_id'],)):
        question, answer = json.loads(row['payload']), json.loads(row['answer'] or '{}')
        action = question.get('action') or {}
        parameters = action.get('parameters') or {}
        if (action.get('type') == 'v2.workflow_hold' and answer.get('choice') == 'amend_plan' and parameters.get('contract_sha') == (root.get('approved') or {}).get('sha')
                and nid in (parameters.get('affected') or [])):
            return True
    return False


def next_action(ledger, selector, node=None, *, conn=None, view=None, observe_project=True):
    """Read-only guidance from the current workflow; it grants or executes nothing. `observe_project=False` is for views (tracking, digest): nothing here then
    hashes the working tree or writes to the project, and the answer rests on recorded evidence; the door that acts (acceptance, handoff, verdict) rechecks.
    With it the working tree is judged, and still nothing is stored in the project."""
    from .verifiers import command as _command
    if observe_project and not _command.reading_only():
        try:
            with _command.leaves_no_objects():
                return next_action(ledger, selector, node, conn=conn, view=view, observe_project=True)
        except _command.ReadIsolationFailed as error:     # a clear stop, not guidance judged on nothing; a door that already acted still reports its own effect
            return dict(kind='inspect', state='blocked', reason=str(error), owner_only=False, grants_authority=False, command=None)
    if conn is None:
        with ledger.transaction() as connection:
            return next_action(ledger, selector, node, conn=connection, view=view, observe_project=observe_project)
    root = plans.anchor_events(ledger, conn, selector)
    view = view or state(ledger, root['selector'], conn)
    selector = root['selector']
    def action(kind, status, reason, *argv, owner=False, **fields):
        return dict(kind=kind, state=status, reason=reason, owner_only=owner, grants_authority=False,
                    command=_operator_command(ledger, *argv) if argv else None, **fields)
    if root['status'] == 'accepted': return action('none', 'accepted', 'Owner acceptance is recorded; no further execution is needed.')
    if root['status'] == 'stopped_with_report':
        stopped = root['stopped'].get(root['latest']) or {}
        lead = 'Dừng có báo cáo ở mốc ' + str(stopped.get('milestone')) + ' (' + str(stopped.get('reason')) + '). Không việc mới nào chạy. Chủ sở hữu chọn: duyệt một bản amend để đi tiếp, hoặc kết thúc; bằng chứng được giữ.'
        asked = conn.execute("SELECT id,revision,payload FROM requests WHERE task_id=? AND state='pending' ORDER BY created_at,id", (root['task_id'],)).fetchall()
        for row in asked:
            question = json.loads(row['payload'])
            if (question.get('action') or {}).get('type') == 'v2.plan_stopped':
                return action('read_plan', 'stopped', lead, 'owner', 'answer', row['id'], '--revision', row['revision'], '--choice', '<choice>', '--reference', '<owner-reference>', '--human',
                              owner=True, requests=[row['id']], choices=[o['id'] for o in question.get('options', [])])
        return action('read_plan', 'stopped', lead, 'plan', 'show', selector, owner=True)
    if root['status'] == 'closed': return action('read_plan', 'stopped', 'Chủ sở hữu đã đóng root này; bằng chứng được giữ, không việc mới nào chạy.', 'plan', 'show', selector)
    if root['status'] != 'approved':
        return action('read_plan', 'waiting' if root['status'] == 'proposed' else 'blocked', 'The root is ' + root['status'] + '; read its existing report and current grant.', 'plan', 'show', selector)
    contract = plans.load(ledger, root, root['approved']['revision'])[0]
    grant = authority.effective(contract)
    limit = None if grant.get('apply_to_project') else 'apply_to_project is not granted; handoff will require an owner-approved contract amendment.'
    q5_owner = bool(grant.get('declared')) and 'Q5' not in grant.get('self_decide', [])
    records = view['nodes']
    if node is not None and node not in records: raise LedgerError('Unknown internal node ' + node + '.')
    room = ip.ceilings(ledger, conn, root)
    def stopped(reason, **fields):
        """No door inside this root can move it on: say so, with what is kept, instead of naming a door that refuses."""
        return action('owner_decision', 'stopped', reason + ' ' + SEALED, 'plan', 'show', selector, owner=True, **fields)
    pending = sorted({r for n, rows in view.get('request_blockers', {}).items() if node is None or n == node for r in rows})
    if pending:
        return action('owner_decision', 'held', 'An existing owner request holds this work: ' + ', '.join(pending) + '. Read and answer that request; no repair is authorized by this guidance.', 'plan', 'show', selector, owner=True, requests=pending)
    definition_nodes = (view.get('definition') or {}).get('nodes', [])
    if view.get('definition') and view['definition_contract_sha'] != view['contract_sha']:
        # A new approved revision: the evidence of every node was bound to the old one, so all of them run again in the new one. The cost is the whole plan.
        calls, seconds = sum(n['budget_calls'] for n in definition_nodes), sum(n['estimate_seconds'][1] for n in definition_nodes)
        if room['remaining_seconds'] <= 0 or room['remaining_calls'] < calls:
            return stopped('Bản duyệt mới cần chạy lại ' + str(calls) + ' call (' + ', '.join(n['id'] for n in definition_nodes) + '); root còn ' + str(room['remaining_calls']) + ' call và ' + str(int(room['remaining_seconds'])) + ' giây.')
        return action('revise_plan', 'waiting', 'Bản duyệt đã đổi: gắn kế hoạch nội bộ vào bản ' + str(view['contract_revision']) + ' bằng engine revise (giữ nguyên các node trong engine state nếu không cần đổi). '
                      'Bằng chứng cũ thuộc bản trước nên mọi node chạy lại: ' + str(calls) + ' call, tối đa ' + str(seconds) + ' giây.',
                      'engine', 'revise', selector, '--file', '<revision.json>', cost={'calls': calls, 'seconds': seconds, 'nodes': [n['id'] for n in definition_nodes]})
    from . import review_dispatch
    for run in reversed(review_dispatch._run_rows(conn, root['task_id'])):
        nid = (run.get('subject') or {}).get('node')
        if nid not in records or (node is not None and nid != node) or run.get('parent'): continue
        if run['state'] == 'held':
            return action('release_check', 'waiting', 'Lần kiểm của node ' + nid + ' không rõ kết quả và không có kết quả nào đã phát hành: xem nó đã làm gì, rồi ghi quyết định bằng release-check để cho chạy lại. Không gì tự chạy lại.',
                          'engine', 'release-check', selector, run['run_id'], '--reason', '<reason>', node=nid, run=run['run_id'])
        if run['state'] in ('running', 'issued'):
            return action('reconcile_check', 'waiting', 'The existing check is ' + run['state'] + '; reconcile its retained result before any retry.',
                          'engine', 'reconcile-check', selector, run['run_id'], node=nid, run=run['run_id'])
    if node is None:
        from . import verdict as verdicts
        held_runs = verdicts.held_runs(conn, root['task_id'])
        held_runs.update({run['run_id']: run for run in verdicts.runs_to_hold(ledger, conn, root['task_id'])})
        if held_runs:
            run_id, hold = next(iter(held_runs.items()))
            return action('release_run', 'held', 'Lần chạy verdict của mốc ' + str(hold.get('milestone')) + ' không rõ kết quả: xem verifier đã làm gì, rồi ghi quyết định bằng release-run để cho chạy lại. Không gì tự chạy lại.',
                          'verdict', 'release-run', '--plan', selector, '--run', str(run_id), '--reason', '<reason>', run=run_id, milestone=hold.get('milestone'))
    def closure(nid):
        return set(dependency_core.affected_tasks(ip.influence_projection(definition_nodes), [nid]))
    def recovery_cost(nid):
        affected = closure(nid)
        return sum(n['budget_calls'] for n in definition_nodes if n['id'] in affected or records[n['id']].get('state') not in ('verified', 'accepted'))
    def recovery_room(nid):
        return room['remaining_seconds'] > 0 and room['remaining_calls'] >= recovery_cost(nid)
    def no_room(nid, what):
        return stopped(what + ' Việc sửa ở ' + nid + ' cần ' + str(recovery_cost(nid)) + ' call; root còn ' + str(room['remaining_calls']) + ' call và ' + str(int(room['remaining_seconds'])) + ' giây.', node=nid)
    from . import recovery_policy, repair_tasks
    def recover(failed_node, receipt, targets, lead):
        """The way on from one failed receipt, from the decision the bounded policy recorded for it."""
        decision = recovery_policy.decision_for(conn, root['task_id'], receipt, root['approved']['revision'])
        disposition = (decision or {}).get('disposition')
        if disposition == 'blocked':
            return action('owner_decision', 'stopped', lead + ' Đã dùng hết đường sửa tự động cho lỗi này (' + str(((decision or {}).get('diagnosis') or {}).get('next')) + '). Bằng chứng được giữ. '
                          'Đi tiếp cần một bản amend do chủ sở hữu duyệt.', 'plan', 'show', selector, owner=True, node=failed_node, source_receipt=receipt)
        if disposition == 'diagnose':
            return action('replan', 'waiting', lead + ' Đã sửa đủ số lần cho phép với cùng lỗi: đề xuất một cách khác thật sự bằng engine replan (failed_node, nodes đã đổi, reason, evidence gồm receipt lỗi). Mỗi lỗi có một lần.'
                          + (' Q5 chưa giao: lệnh sẽ tạo câu hỏi cho chủ sở hữu.' if q5_owner else ''),
                          'engine', 'replan', selector, '--file', '<replan.json>', node=failed_node, source_receipt=receipt, replan_file={'failed_node': failed_node, 'nodes': '<nodes>', 'reason': '<reason>', 'evidence': [receipt]})
        choices = [{'target': t, 'calls': recovery_cost(t), 'runs_again': sorted(closure(t))} for t in targets]
        return action('diagnose', 'waiting', lead + ' Xem chẩn đoán bằng engine diagnose, rồi engine repair --file với target là node sửa'
                      + (' (chọn một trong: ' + ', '.join(c['target'] + ' ' + str(c['calls']) + ' call' for c in choices) + ')' if len(choices) > 1 else (' ' + targets[0] + ' (' + str(choices[0]['calls']) + ' call)' if choices else ''))
                      + '.' + (' Q5 chưa giao: engine repair sẽ tạo câu hỏi cho chủ sở hữu, không tạo bản sửa.' if q5_owner else ''),
                      'engine', 'diagnose', selector, failed_node, node=failed_node, source_receipt=receipt, repair_targets=choices, needs_owner_decision=q5_owner,
                      repair_file={'target': targets[0] if targets else '<target>', 'failed_node': failed_node, 'reason': '<reason>', 'evidence': [receipt]})
    held = [(n, r) for n, r in records.items() if r.get('phase') == 'held' and (node is None or n == node)]
    if held:
        nid, record = held[0]
        reason = record.get('reason') or 'The node is held; inspect its retained evidence.'
        cause = record.get('cause') or reason
        if record.get('classification') in ('U1', 'U2', 'U3', 'U4'):
            asked = next((r for r in _pending_holds(conn, root) if nid in (r['parameters'].get('affected') or [nid])), None)
            if asked:
                return action('owner_decision', 'held', cause + ' Chủ sở hữu trả lời câu hỏi ' + asked['id'] + ' bằng một trong: ' + ', '.join(asked['options']) + '.',
                              'owner', 'answer', asked['id'], '--revision', asked['revision'], '--choice', '<choice>', '--reference', '<owner-reference>', '--human',
                              owner=True, node=nid, requests=[asked['id']], choices=asked['options'])
            if _amend_chosen(conn, root, nid):
                return action('amend_grant', 'held', cause + ' Chủ sở hữu đã chọn sửa hợp đồng: đề xuất bản amend giao đúng quyền này, rồi chủ sở hữu duyệt. Trả lời đó chưa cấp quyền gì.',
                              'plan', 'amend', selector, '--file', '<contract.json>', '--reason', '<reason>', '--author', '<author>', node=nid)
            return action('owner_decision', 'held', cause + ' Read the existing owner decision; this guidance cannot authorize the held action.', 'plan', 'show', selector, owner=True, node=nid)
        recovery = record.get('recovery_action')
        if not recovery_room(nid):
            return no_room(nid, cause + ' The remaining root time/calls cannot admit the recovery; no automatic retry or budget reset.')
        if recovery is None and record.get('classification') == 'executor_stopped' and record.get('trigger') in ('execution_cap', 'deadline'):
            recovery = 'owner_decision' if room['remaining_seconds'] <= 0 else 'revise_node'
        if recovery == 'owner_decision': return stopped(cause, node=nid)
        if recovery == 'revise_node': return action('revise_node', 'held', reason + ' Use engine revise PLAN --file <revision.json>.', 'engine', 'revise', selector, '--file', '<revision.json>', node=nid)
        if record.get('classification') == 'unknown' or str(record.get('classification', '')).startswith('executor_'):
            return action('inspect_execution', 'held', reason + ' Inspect the existing attempt/process receipt in engine state; no automatic replay or confirmed stop is inferred.', 'engine', 'state', selector, node=nid)
        return action('diagnose', 'held', reason + ' Inspect engine diagnose before changing the held work.', 'engine', 'diagnose', selector, nid, node=nid)
    if view['active_nodes']: return action('observe', 'waiting', 'A managed attempt is still running; observe its existing attempt, do not dispatch again.', 'engine', 'state', selector)
    failed = [n for n, r in records.items() if r.get('verification_result') == 'fail' and (node is None or n == node)]
    if failed:
        nid = failed[0]
        if not recovery_room(nid):
            return no_room(nid, 'The failed node needs recovery but the remaining root budget is insufficient.')
        byid = {n['id']: n for n in definition_nodes}
        targets = [nid] if byid[nid]['write'] and not byid[nid]['integration'] else [n['id'] for n in definition_nodes if n['write'] and not n['integration'] and nid in closure(n['id'])]
        return recover(nid, records[nid]['verification_receipt'], targets, 'The check failed.')
    # External milestone findings can be repaired through the same node repair
    # door. They must not trap the node that is explicitly assigned the repair.
    from . import findings
    opened = findings.list_findings(ledger, selector, open_only=True) if namespaces.has_capability(root, 'finding-register') else []
    external = [f for f in opened if not f.get('internal')]
    if external:
        # Recorded verdicts are enough to name the step; only an acting door needs today's tree.
        recorded = plans.milestone_views(contract, root, root['approved']['revision'], ledger if observe_project else None, conn=conn, recorded_environment=True)
        passed = {v['id']: v for v in recorded if v['state'] == 'passed'}
        for finding in external:
            if finding['node'] in passed:
                last = passed[finding['node']]['last_verdict']
                same = last.get('artifact_sha') in (finding.get('artifact_sha'), finding.get('candidate'), (finding.get('last_observed') or {}).get('artifact_sha'))
                if same:
                    return action('reject_finding', 'blocked', 'Finding ' + finding['id'] + ' mở trên đúng cây vừa kiểm đạt, nên đây không phải bản đã sửa và recheck sẽ từ chối. Nếu lần đỏ là do môi trường hoặc không phải lỗi, ghi lý do có bằng chứng bằng findings reject; nếu là lỗi thật, sửa rồi kiểm lại.',
                                  'findings', 'reject', selector, finding['id'], '--receipt', last['receipt'], '--artifact-sha', last['artifact_sha'], '--reason', '<reason>', finding=finding['id'])
                return action('recheck_findings', 'blocked', 'A passing verdict still has finding ' + finding['id'] + '. Recheck that finding against this receipt.',
                              'findings', 'recheck', selector, finding['id'], '--receipt', last['receipt'], finding=finding['id'])
        covered = set(view.get('finding_covered') or ())
        for finding, receipt, _ in repair_tasks.final_failures(ledger, conn, view):
            if finding['id'] in covered: continue
            checking = [n for n in definition_nodes if finding['node'] in {c['id'] for c in n['checks']}]
            owners = [n['id'] for n in checking if n['write'] and not n['integration']]
            failed_node = owners[0] if owners else (checking[0]['id'] if checking else None)
            if failed_node is None: continue
            targets = owners or [n['id'] for n in definition_nodes if n['write'] and not n['integration'] and failed_node in closure(n['id'])]
            if not targets: continue
            best = min(targets, key=recovery_cost)
            if not recovery_room(best):
                return no_room(best, 'Final-verdict repair exceeds the remaining root budget.')
            return recover(failed_node, receipt, sorted(targets, key=lambda t: (t != failed_node, t)), 'Mốc ' + finding['node'] + ' đỏ ở verdict cuối (finding ' + finding['id'] + ').')
    gate = finding_gate(view)
    for finding in opened:
        # A node finding whose failed generation a revision has moved (an amendment re-bound the plan, or a replan): still the repair door's to answer.
        nid = finding['node']
        if not finding.get('internal') or nid not in records or finding['id'] not in gate.get(nid, ()): continue
        carried = repair_tasks._carried(ledger, conn, view, nid, records[nid])
        if carried is None: continue
        byid = {n['id']: n for n in definition_nodes}
        targets = [nid] if byid[nid]['write'] and not byid[nid]['integration'] else [n['id'] for n in definition_nodes if n['write'] and not n['integration'] and nid in closure(n['id'])]
        if not targets: continue
        if not recovery_room(min(targets, key=recovery_cost)):
            return no_room(nid, 'Finding ' + finding['id'] + ' cần sửa nhưng không đủ ngân sách còn lại.')
        return recover(nid, carried[0], targets, 'Finding ' + finding['id'] + ' của node ' + nid + ' còn mở.')
    produced = [n for n, r in records.items() if r.get('state') == 'produced' and r.get('verification_result') != 'pass']
    if produced:
        nid = produced[0]
        if room['remaining_seconds'] <= 0:
            return stopped('Root deadline exhausted before verification; no new verifier may start.', node=nid)
        return action('verify_node', 'verification_required', f'Đầu ra đã tạo, chờ kiểm. Run engine verify {selector} {nid}.' + (' ' + limit if limit else ''), 'engine', 'verify', selector, nid, node=nid, delivery_limit=limit)
    ready_nodes = _ready(view)
    if ready_nodes:
        cost = next(n['budget_calls'] for n in definition_nodes if n['id'] == ready_nodes[0]['id'])
        if room['remaining_seconds'] <= 0 or room['remaining_calls'] < cost:
            return stopped('The remaining root deadline/call budget cannot admit the next node.', delivery_limit=limit)
        return action('step', 'ready', 'A node is ready inside the existing grant; use engine step --managed.' + (' ' + limit if limit else ''), 'engine', 'step', selector, '--managed', delivery_limit=limit)
    if not records:
        return action('revise_plan', 'waiting', 'The root is approved but has no internal task plan; prepare its nodes inside the existing grant.', 'engine', 'revise', selector, '--file', '<revision.json>')
    if not verification_ready(ledger, selector):
        parts = []
        if view.get('unknown_blockers'): parts.append('điều chưa biết giữ ' + ', '.join(sorted(view['unknown_blockers'])))
        if gate: parts.append('finding giữ ' + ', '.join(sorted(gate)) + ' (' + ', '.join(sorted({f for ids in gate.values() for f in ids})) + ')')
        if not any(n['integration'] for n in definition_nodes): parts.append('kế hoạch thiếu node tích hợp')
        return action('inspect', 'blocked' if parts else 'waiting', 'Chưa bàn giao được: ' + ('; '.join(parts) if parts else 'bằng chứng đầu vào của một node không còn khớp node nguồn') + '. Xem engine state; không có lệnh nào được phép bỏ qua điều này.', 'engine', 'state', selector, delivery_limit=limit)
    proof = handoff_evidence(ledger, selector)
    # an unchanged tree is delivered by observation, without the apply grant: with that proof recorded the limit has nothing left to hold
    if limit and not proof: return action('amend_grant', 'handoff_blocked', limit + ' No owner acceptance or project apply was performed.', 'plan', 'show', selector, owner=True, delivery_limit=limit)
    if not proof:
        if room['remaining_seconds'] <= 0:
            return stopped('Root deadline exhausted before project handoff; no new project apply is authorized.')
        return action('handoff', 'handoff_ready', 'Các node đã kiểm xong; bước tiếp theo: engine handoff để bàn giao trong quyền đã duyệt.', 'engine', 'handoff', selector)
    artifact = proof['delivered_artifact']
    if observe_project:
        from .verifiers import command
        try: observed = command.artifact_sha(ledger.project)
        except command.SnapshotFailed as error:
            return action('inspect', 'blocked', str(error), 'plan', 'show', selector)
        if observed != artifact:
            return action('inspect', 'blocked', 'Project changed after handoff; preserve the edits and reconcile them before acceptance. No old receipt certifies the changed tree.', 'plan', 'show', selector)
    views = plans.milestone_views(contract, root, root['approved']['revision'], ledger, artifact=artifact, conn=conn, recorded_environment=True)
    missing = [m['id'] for m in views if m['state'] != 'passed' or m.get('stale')]
    if missing:
        mid = missing[0]
        if room['remaining_seconds'] <= 0:
            return stopped('Root deadline exhausted before the required final verdict; existing proof has not yet been recorded as that verdict.')
        return action('verify_milestone', 'verification_required', f'Đã bàn giao; cần ghi verdict mốc {mid}: verdict run (bằng chứng còn hiệu lực được xét dùng lại).', 'verdict', 'run', '--plan', selector, '--milestone', mid, milestone=mid)
    if namespaces.has_capability(root, 'finding-register') and opened:
        return action('recheck_findings', 'blocked', 'Passing milestones still have an unresolved finding; inspect findings and its current receipt.', 'findings', 'list', selector)
    return action('owner_accept', 'awaiting_acceptance', 'Đủ bằng chứng bàn giao và verdict; chờ chủ sở hữu nghiệm thu, không có worker đang chạy.'
                  + ('' if observe_project else ' Lệnh nghiệm thu sẽ kiểm lại cây hiện tại.'),
                  'owner', 'accept', selector, '--revision', str(root['approved']['revision']), '--artifact-sha', artifact,
                  '--reference', '<owner-reference>', '--human', owner=True, artifact=artifact, recorded_only=not observe_project)


def _notify_held(ledger, selector):
    """Publish each current held transition once through the existing notice/outbox."""
    wrote = False
    with ledger.transaction(write=True) as conn:
        view = state(ledger, selector, conn)
        for nid, record in view['nodes'].items():
            if record.get('phase') != 'held': continue
            if view.get('request_blockers', {}).get(nid): continue  # the existing typed request already owns this notification
            row = conn.execute("SELECT seq,payload FROM events WHERE task_id=? AND kind='node.held' AND json_extract(payload,'$.node')=? ORDER BY seq DESC LIMIT 1", (view['root'], nid)).fetchone()
            if row is None: continue
            cause = f'node-held:{nid}:{record["generation"]}:{row["seq"]}'
            if conn.execute("SELECT 1 FROM events WHERE task_id=? AND kind='notice.exception' AND json_extract(payload,'$.cause')=?", (view['root'], cause)).fetchone(): continue
            need = next_action(ledger, selector, nid, conn=conn, view=view)
            facts = json.loads(row['payload'])
            evidence = [f'event:{row["seq"]}'] + ([facts['process_receipt']] if facts.get('process_receipt') else [])
            plans.emit(ledger, conn, view['root'], 'notice.exception', dict(version=1, category='execution', cause=cause,
                plan=namespaces.parse(selector)[0], revision=view['contract_revision'], reason=facts['reason'], evidence=evidence,
                node=nid, generation=record['generation'], user_action=need['reason'], next_action=need,
                grants_authority=False, creates_owner_request=False))
            wrote = True
    if wrote:
        from .notification_cli import best_effort
        return best_effort(ledger)
    return None


def step(ledger, selector, executor, *, control=None, slots=1, _target=None, _swept=False, checker=None, _peer=None):
    mark_epoch(ledger, selector)
    current = state(ledger, selector)
    if current['root_status'] == 'accepted':
        need = next_action(ledger, selector, view=current)
        return {'state': need['state'], 'reason': need['reason'], 'next_action': need}
    result = _step(ledger, selector, executor, control=control, slots=slots, _target=_target, _swept=_swept, checker=checker, _peer=_peer)
    try:
        _notify_held(ledger, selector)
        if result.get('state') in ('held', 'waiting', 'produced') and 'next_action' not in result:
            result['next_action'] = next_action(ledger, selector, result.get('node'))
            if result['next_action'].get('delivery_limit'): result['delivery_limit'] = result['next_action']['delivery_limit']
            if result['state'] == 'waiting' and 'tools_in_progress' not in (result.get('reasons') or ()) and result['next_action']['state'] in ('handoff_ready', 'handoff_blocked', 'verification_required', 'awaiting_acceptance'):
                result.update(state=result['next_action']['state'], reason=result['next_action']['reason'])
    except Exception as error:                        # a projection/delivery fault must not discard the committed executor outcome
        result['operator_guidance_pending'] = str(error)[:300]
    return result


def run_batch(ledger,selector,executor,*,slots=1,control=None,checker=None):
    """Run the existing scheduler's bounded batch through the same step port."""
    mark_epoch(ledger, selector)                       # review of dev22 (P2): before the reconcile below writes
    swept=[row for row in reconcile_orphans(ledger,selector,executor,control=control) if row.get('state')]   # 2.3-B: cleanup before takeover
    adopted=[]
    for _ in range(201):                        # W37b: candidates saved before a lost controller are adopted first (bounded: one per node)
        result=adopt_managed(ledger,selector)
        if not result:break
        adopted.append(result)
    if adopted:return {'slots':slots,'results':adopted,'state':'adopted'}
    view=state(ledger,selector)
    choices=_ready(view,slots)
    if slots==2:
        declaration=getattr(executor,'declaration',None)
        if declaration is None or not declaration.supports('isolate'):
            raise LedgerError('Parallel execution requires a declared isolate capability.')
    peers,tools,skipped=({},[],None)
    if 'execution-mode' in view['capabilities']:
        # 2.4-C: one choice per batch - is the second ready node worth the second slot? - and the produced nodes whose checks need no model
        choices,peers,skipped=_batch_choice(ledger,view,choices,executor,slots)
        tools=_pick_tools(ledger,view,checker,choices) if checker is not None else []   # bounded, independent of each other and the workers
        if not choices and not tools:
            return {'slots':slots,'results':[skipped] if skipped else [_wait(ledger,view,None,None,swept)],
                    'state':'waiting',**({'reconciled':swept} if swept else {})}
    if not choices and not tools:return {'slots':slots,'results':[],'state':'waiting',**({'reconciled':swept} if swept else {})}
    def execute(choice):
        try:return step(ledger,selector,executor,control=control,slots=slots,_target=choice['id'],_swept=True,_peer=peers.get(choice['id']))
        except LedgerError as error:return {'node':choice['id'],'state':'waiting','reason':str(error)}
    def check(nid):
        try:return step(ledger,selector,executor,control=control,slots=slots,_target=nid,_swept=True,checker=checker)
        except Exception as error:return {'node':nid,'state':'waiting','mode':'tools','reason':str(error)[:500]}   # never loses the batch
    with ledger.transaction() as conn:
        marker=conn.execute('SELECT COALESCE(MAX(seq),0) FROM events WHERE task_id=?',(view['root'],)).fetchone()[0]
    with ThreadPoolExecutor(max_workers=slots+len(tools)) as pool:      # tools take no worker slot and start no child task
        futures=[pool.submit(check,nid) for nid in tools]+[pool.submit(execute,choice) for choice in choices]
        results=[future.result() for future in futures]+([skipped] if skipped else [])
    if peers:_correct_overlap(ledger,selector,view,peers,marker)
    return {'slots':slots,'results':results,**({'reconciled':swept} if swept else {})}


def release_paused(ledger,selector,nid,executor):
    """Adopt the same safe-point candidate after its original inputs are clear."""
    mark_epoch(ledger, selector)                       # review of dev22 (P2)
    with ledger.transaction(write=True) as conn:
        root,_,sha=ip.context(ledger,conn,selector,'sequential-engine')
        view=state(ledger,root['selector'],conn)
        record=view['nodes'].get(nid)
        if (not record or record['phase']!='held' or record.get('classification')!='executor_paused'
                or not _publication_current(view,view,nid) or view['definition_contract_sha']!=sha):
            raise LedgerError('Only the current safe-point paused candidate with clear prerequisites can be released.')
        for source,binding in record['inputs'].items():
            if any(binding[key]!=view['nodes'][source][key] for key in ('artifact','generation')):
                raise LedgerError('Paused candidate inputs changed; reverify the new generation instead of reusing it.')
        observed=executor.state(record['attempt'])
        candidate=record.get('retained_candidate')
        if (observed['state']!='paused' or not observed.get('safe_point_acknowledged')
                or not candidate or observed.get('candidate')!=candidate):
            raise LedgerError('A matching acknowledged safe-point candidate is required; unknown work is never replayed.')
        body=json.loads(Snapshots(ledger.state_root).read_blob(candidate['receipt']))
        if body.get('attempt')!=record['attempt'] or body.get('artifact')!=candidate['artifact']:
            raise LedgerError('Paused candidate receipt does not bind the original attempt/artifact.')
        if body.get('partial') is True:
            # W36 (T07b E16): the paused worker had work left -> continue with a NEW attempt from this candidate; the old attempt is
            # not reused for execution and the budget it spent stays spent.
            exhausted=_rounds_exhausted(ledger,conn,view,nid,candidate,body)
            if exhausted:return exhausted
            _continue(ledger,conn,view,nid,candidate,record['attempt'],body.get('continuation'))
            return {'node':nid,'state':'continuing','generation':record['generation']+1,'resume_artifact':candidate['artifact'],
                    'continues_attempt':record['attempt'],'reused_safe_candidate':False}
        gated=_knowledge_gate(ledger,conn,view,nid,candidate,record['attempt'])                  # 2.4-B
        if gated:return dict(gated,reused_safe_candidate=False)
        _event(ledger,conn,view,nid,'node.produced',progress_status='unknown',reused_safe_candidate=True,**candidate)
    return {'node':nid,'state':'produced','reused_safe_candidate':True,**candidate}


def _continue(ledger, conn, view, nid, candidate, attempt_id, continuation):
    """W36 (T07b E16): a new generation of `nid` that starts from `candidate` (the partial result of `attempt_id`). Written as
    `node.resumed`, the existing class-B kind the state projector already turns into a fresh pending record (generation + 1);
    the next `step` dispatches a NEW attempt whose base is the partial candidate. Nothing here resets a budget or a deadline."""
    _event(ledger, conn, view, nid, 'node.resumed', resume_artifact=candidate['artifact'], continues_attempt=attempt_id,
           continuation=continuation, reason='work remains after the safe point: a new attempt continues it', budget_reset=False)


def _execution_of(checker, item):
    """The execution identity of the port about to run: only the production CandidateChecker states it, from the approved contract and
    the effective environment. Any other callable has no sourced identity: it may run, its result is never reusable by identity."""
    from ..common_verification import CandidateChecker, InvestigationChecker
    return checker.execution_identity(item) if type(checker) in (CandidateChecker, InvestigationChecker) else None


def verify(ledger, selector, nid, checker, *, door='engine.verify'):
    """The required check of a produced node, through one run per request (review_dispatch): the same request running elsewhere is observed
    (status pending, same run id), an unknown outcome is held (no replay), an issued result is completed from its receipt."""
    from . import review_dispatch
    mark_epoch(ledger, selector)
    with ledger.transaction() as conn:
        root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        if nid not in view['nodes'] or view['nodes'][nid]['state'] != 'produced' or view['nodes'][nid]['phase'] == 'held':
            record = view['nodes'].get(nid) or {}
            run = review_dispatch.published_run(conn, root['task_id'], nid, record.get('verification_receipt')) if record.get('verification_receipt') else None
            raise LedgerError('Only the current produced node can be verified.' + (
                f' Node {nid} was verified by run {run} (receipt {record["verification_receipt"][:12]}); nothing was dispatched.' if run else ''))
        item = next(node for node in view['definition']['nodes'] if node['id'] == nid)
        artifact = view['nodes'][nid]['artifact']
        ctx = ip.ceilings(ledger, conn, root)
    decision = review_dispatch.required(ledger, root['selector'], nid, [check['id'] for check in item['checks']])
    if decision['action'] != 'REVIEW':
        raise LedgerError('The required verification is held or deferred by its rule decision.')
    with ledger.transaction() as conn:
        current = state(ledger, root['selector'], conn)
        if not _publication_current(current, view, nid) or current['nodes'][nid]['artifact'] != artifact:
            raise LedgerError('The node changed before checker dispatch; recompute its required decision.')
    with ledger.transaction(write=True) as conn:                                                 # 2.4-B: nothing is verified on changed knowledge
        current = state(ledger, root['selector'], conn)
        mine = current['nodes'][nid]
        gated = (_knowledge_gate(ledger, conn, current, nid, {'artifact': artifact, 'receipt': mine.get('receipt')}, mine['attempt'])
                 if mine.get('attempt') and _publication_current(current, view, nid) else None)
    if gated:
        raise LedgerError('The knowledge or sources delivered to this candidate changed since it was produced; nothing was verified (the node is '
                          + gated['state'] + '): ' + '; '.join(str(c.get('id') or c.get('path') or c.get('node')) + ' ' + c['reason']
                                                                for c in gated['knowledge_changed']['critical'][:5]))
    claim, request = review_dispatch.claim_node_check(ledger, root['selector'], nid, execution=_execution_of(checker, item), door=door,
                                                      expected=(artifact, view['nodes'][nid]['generation']))
    if claim['status'] in ('pending', 'held'):
        return review_dispatch.run_held_view(root['selector'], nid, claim, request)
    if claim['status'] == 'issued':
        with ledger.transaction() as conn:
            run = review_dispatch._parented(review_dispatch._runs(conn, root['task_id']))[claim['run_id']]
        return _evaluated_skill(ledger, root['selector'], nid, publish_issued(ledger, root['selector'], run))
    run_id = claim['run_id']
    token = review_dispatch._CURRENT.set(run_id)
    try:
        observed = checker(item, artifact)
    except BaseException as error:
        if isinstance(error, review_dispatch.NotDispatched) or getattr(error, 'not_dispatched', False):   # refused before any verifier ran: known outcome
            with ledger.transaction(write=True) as conn:
                review_dispatch.finish_check(ledger, conn, root['task_id'], run_id, outcome='not_dispatched', reason=str(error)[:500])
            if isinstance(error, review_dispatch.NotDispatched):
                blocker = error.claim
                return review_dispatch.run_held_view(root['selector'], nid, dict(claim, status='held' if blocker.get('status') == 'held' else 'pending', reason=str(error)[:500],
                                                                                 run_id=blocker.get('run_id') or run_id, door=blocker.get('door') or claim['door'], next=blocker.get('next')), request)
        else:
            review_dispatch._hold(ledger, root['selector'], run_id, 'Outcome unknown: ' + type(error).__name__ + ' while the checker ran and no result was issued.')
        raise
    finally:
        review_dispatch._CURRENT.reset(token)
    rows = observed.get('checks', []) if isinstance(observed, dict) and isinstance(observed.get('checks'), list) else []
    configured = {check['id'] for check in item['checks']}
    actual = {row.get('id') for row in rows if isinstance(row, dict)}
    matches = isinstance(observed, dict) and observed.get('artifact') == artifact
    passed = matches and len(rows) == len(configured) and actual == configured and all(isinstance(row, dict) and row.get('result') == 'pass' for row in rows)
    evidence_errors = []
    for row in rows:
        try:
            if not isinstance(row, dict) or not row.get('evidence'): raise LedgerError('A check needs durable evidence.')
            Snapshots(ledger.state_root).read_blob(row['evidence'])
        except (OSError, LedgerError) as error:
            passed = False
            evidence_errors.append(str(error)[:300])
    failed = (matches and len(rows) == len(configured) and actual == configured and not evidence_errors
              and any(row.get('result') == 'fail' for row in rows)
              and all(row.get('result') in ('pass', 'fail', 'blocked') for row in rows))
    from .verifiers import command
    body = {'kind': 'node-verifier-receipt', 'checkout_policy': command.CHECKOUT_POLICY, 'root': root['task_id'], 'node': nid,
            'internal_revision': view['internal_revision'], 'generation': view['nodes'][nid]['generation'],
            'artifact': artifact, 'inputs': view['nodes'][nid]['inputs'], 'observed': observed,
            'evidence_errors': evidence_errors, 'checks_sha': content_hash(item['checks']),
            'result': 'pass' if passed else 'fail' if failed else 'inconclusive'}
    receipt = Snapshots(ledger.state_root).blob(canonical(body).encode())
    issued = review_dispatch.issue_check(ledger, root['selector'], run_id, receipt)              # the effect is known from here on
    run_view = review_dispatch.node_check_view(claim, executed=True, request=request)
    if issued != 'running':                                                                      # held or closed meanwhile: evidence kept, only reconcile publishes
        return dict(body, status='late', receipt=receipt, check_run=run_view,
                    reason='The result arrived after this run was held or closed; it is kept as evidence and was not published.',
                    **({'next': review_dispatch._next(root['selector'], run_id)} if issued == 'held' else {}))
    return _evaluated_skill(ledger, root['selector'], nid,
                            _publish_verification(ledger, root, contract, sha, view, nid, item, artifact, body, receipt, ctx, run_id, run_view))


def _evaluated_skill(ledger, selector, nid, result):
    """DEV31-D (#41): once the node's verification is published, the skill delivered to its attempt (if any) is evaluated with the outcome
    of that verification (skill_delivery.evaluate_node reads it from the engine state; nothing comes from a caller). Best effort and
    after the fact: no delivered skill, no pass/fail yet or any error leaves the verification result exactly as published."""
    try:
        with ledger.transaction() as conn:
            if not conn.execute("SELECT 1 FROM events e JOIN tasks t ON t.id=e.task_id WHERE t.project_id=? AND e.kind='skill.delivery' LIMIT 1",
                                (ledger.project_id,)).fetchone():
                return result
        from .. import skill_delivery
        skill_delivery.evaluate_node(ledger, selector, nid)
    except Exception:
        pass
    return result


def _publish_verification(ledger, root, contract, sha, view, nid, item, artifact, body, receipt, ctx, run_id, run_view):
    """The one publication of an issued node result: node.verification and the end of its run commit together."""
    from . import review_dispatch
    observed = body['observed']
    configured = {check['id'] for check in item['checks']}
    if isinstance(observed, dict) and observed.get('artifact') == artifact:
        ip.decide(ledger, root, contract, sha, {'kind': 'decision', 'q': 'Q9', 'nodes': [nid],
                  'evidence': [receipt], 'artifact_matches': True}, ctx, 'onecrew.engine')
    with ledger.transaction(write=True) as conn:
        settled = review_dispatch._runs(conn, root['task_id']).get(run_id, {}).get('finished')
        if settled:                                         # another door completed this very run from its issued receipt: one publication
            return dict(body, status=settled.get('outcome'), receipt=settled.get('receipt'), check_run=run_view)
        current = state(ledger, root['selector'], conn)
        publish = (_publication_current(current, view, nid)
                   and current['nodes'][nid]['artifact'] == artifact and current['nodes'][nid]['phase'] != 'held')
        changed = None
        if publish and current['nodes'][nid].get('attempt'):
            # 2.4-B (review B-R02): the knowledge or sources of the candidate are judged again where the verification is written
            from . import working_context
            mine = current['nodes'][nid]
            again = working_context.decide(ledger, Snapshots(ledger.state_root), root['selector'], nid, mine['attempt'], receipt_key=mine.get('receipt'))
            if again['action'] != 'publish':
                _retain(ledger, conn, view, nid, 'Knowledge or sources delivered to this candidate changed while the checker ran', receipt=receipt)
                changed = _knowledge_apply(ledger, conn, current, nid, {'artifact': artifact, 'receipt': mine.get('receipt')}, mine['attempt'], again)
                publish = False
        if publish:
            _event(ledger, conn, current, nid, 'node.verification', result=body['result'], receipt=receipt, run_id=run_id)
        elif changed is None:
            _retain(ledger, conn, view, nid, 'Root or node changed while checker ran', receipt=receipt)
        review_dispatch.finish_check(ledger, conn, root['task_id'], run_id, outcome='published' if publish else 'stale', receipt=receipt, applicable=publish)
    if changed is not None:
        raise LedgerError('The knowledge or sources delivered to this candidate changed while its checker ran; the verification was retained, not '
                          'written (the node is ' + changed['state'] + ').')
    if publish and body['result'] == 'pass':
        # W48a: a verified node is a finished task; the context entry cites the published verifier receipt (code, no model).
        from . import context
        try:
            context.observe(ledger, root['selector'], {'type': 'task_done', 'source': {'type': 'receipt', 'key': receipt},
                            'text': f'Node {nid} (generation {view["nodes"][nid]["generation"]}, internal revision {view["internal_revision"]}) verified: '
                                    f'{len(configured)} check(s) passed on artifact {artifact[:12]}.'})
        except LedgerError:
            pass
        # 2.3-A2: the claims this check proved become project knowledge now, while the root is open (knowledge.after_verification)
        from . import knowledge
        try:
            knowledge.after_verification(ledger, root['selector'], nid, view['nodes'][nid].get('receipt'), receipt, body, item)
        except Exception:                           # review r1 #25: the published verification stands whatever the knowledge write does
            pass
    if not publish:
        raise LedgerError('The root or node changed while its checker ran; evidence was retained without verification.')
    body = dict(body, check_run=run_view)
    if 'finding-register' in view['capabilities'] and body['result'] in ('pass', 'fail'):
        # W21 (T11): a failed check of a node is a finding in the shared register, scoped by the node's dependency edges; the same node
        # passing on a later generation closes them. The register, not the engine, owns the transition.
        from . import findings
        try:
            body['findings'] = findings.record_node_verification(ledger, root['selector'], nid, receipt, definition=view['definition']['nodes'])
        except LedgerError as error:
            body['findings'] = {'error': str(error)}
    _forecast(ledger, state(ledger, root['selector']), 'verification-' + receipt[:32], 'Node verification recorded')
    if body['result'] == 'fail':
        from . import recovery_policy
        try:
            body['recovery'] = recovery_policy.assess(ledger, root['selector'], nid)
        except LedgerError as error:
            # A concurrent replan/closure cannot erase the completed check or
            # authorize repair against its now-stale evidence.
            body['recovery'] = {'disposition': 'reconcile', 'reason': str(error),
                                'grants_authority': False, 'creates_owner_request': False}
    from . import incidents
    try:body['learning']=incidents.after_node(ledger,root['selector'],nid,receipt)
    except (OSError,ValueError) as error:
        body['learning']={'status':'pending','reason':str(error),'changes_verification':False}
    return body


def publish_issued(ledger, selector, run):
    """Reconcile: complete a node run from the receipt it issued; the checker is never called. Current facts equal to the run's request
    (execution aside: its configuration is stored only as fingerprints) publish; anything else closes the run stale, unpublished."""
    from . import review_dispatch
    mark_epoch(ledger, selector)
    receipt, subject = run['issued']['receipt'], run['subject']
    nid = subject['node']
    try:
        body = review_dispatch.issued_node_body(ledger, run)
    except LedgerError:
        return review_dispatch.receipt_lost_view(ledger, selector, nid, run)
    with ledger.transaction() as conn:
        root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        ctx = ip.ceilings(ledger, conn, root)
    claim = {'run_id': run['run_id'], 'request_id': run['request']['id'], 'door': run.get('door', 'optional')}
    run_view = review_dispatch.node_check_view(claim, reconciled=True, request=run['request'])
    same = {k: v for k, v in run['request']['identity'].items() if k != 'execution'}
    try:
        now = review_dispatch.node_request(ledger, selector, nid)[3]['identity']
    except LedgerError:
        now = None
    # review of dev19 (P2): a result issued under another checkout policy (before an upgrade) is never published: the node runs again
    from .verifiers import command
    if now is None or {k: v for k, v in now.items() if k != 'execution'} != same or not command.policy_current(body):
        with ledger.transaction(write=True) as conn:
            review_dispatch.finish_check(ledger, conn, root['task_id'], run['run_id'], outcome='stale', receipt=receipt, applicable=False,
                                         reason='The node, its criteria or its inputs changed; this result certifies only its own request.')
        return dict(body, status='stale', receipt=receipt, check_run=run_view)
    item = next(node for node in view['definition']['nodes'] if node['id'] == nid)
    return dict(_publish_verification(ledger, root, contract, sha, view, nid, item, subject['artifact'], body, receipt, ctx, run['run_id'], run_view),
                status='published', receipt=receipt)


def accept_node(ledger, selector, nid):
    mark_epoch(ledger, selector)
    with ledger.transaction() as conn:
        root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        ctx = ip.ceilings(ledger, conn, root)
    if nid not in view['nodes']: raise LedgerError('Unknown internal node.')
    ip.decide(ledger, root, contract, sha, {'kind': 'decision', 'q': 'Q12', 'nodes': [nid],
              'node_state': view['nodes'][nid]['state']}, ctx, 'onecrew.engine')
    with ledger.transaction(write=True) as conn:
        current = state(ledger, root['selector'], conn)
        if (not _publication_current(current, view, nid) or current['nodes'][nid]['state'] != 'verified'
                or current['nodes'][nid]['phase'] == 'held'):
            raise LedgerError('Internal acceptance requires the current verified node.')
        _event(ledger, conn, current, nid, 'node.accepted')
    return state(ledger, root['selector'])['nodes'][nid]


def review_optional(ledger, selector, nid, review_id, checker, artifact, *, execution=None):
    from .review_dispatch import optional
    if execution is None:                          # 2.5-B: the production port states what it executes; nothing else gets a sourced identity
        item = next((node for node in (state(ledger, selector)['definition'] or {}).get('nodes', []) if node['id'] == nid), None)
        execution = _execution_of(checker, item) if item else None
    return optional(ledger, selector, nid, review_id, checker, artifact, execution=execution)


def request_action(ledger, selector, nid, action):
    with ledger.transaction() as conn:
        root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
        view = state(ledger, root['selector'], conn)
        ctx = ip.ceilings(ledger, conn, root)
    if nid not in view['nodes']: raise LedgerError('Unknown internal node.')
    action = dict(action, nodes=[nid])
    result = authority.decide(contract, action, ctx)
    decision = authority.record(ledger, root['task_id'], contract, action, result, name=root['selector'], revision_sha=sha, component='onecrew.engine')
    if not result['in_authority']:
        hold_out_of_authority(ledger, root, sha, view, ctx, nid, action, result, decision)
    return result


def hold_out_of_authority(ledger, root, sha, view, ctx, nid, action, result, decision, affected=None):
    """The one hold for an action OneCrew may not take by itself (request_action, and since round 8 G the Q5 repair of a root that does not
    delegate Q5): `affected` (default: nid and its dependents) is held at its current generation, and a U1-U4 class gets ONE
    `v2.workflow_hold` decision card for the owner (HD-08). The action is NOT performed here or by the answer: an owner `continue`
    (answer_effects -> resume_held) resumes the held nodes inside the existing grant (grants_authority False,
    original_unauthorized_action_executed False). Returns the request view, or None for a hold without a U class."""
    if affected is None:
        affected = dependency_core.affected_tasks(ip.projection(view['definition']['nodes']), [nid])
    with ledger.transaction(write=True) as conn:
        current = state(ledger, root['selector'], conn)
        for target in sorted(affected):
            record = current['nodes'][target]
            if record.get('phase') == 'held' and record.get('classification') == result['class'] and record.get('reason') == result['reason']: continue    # the same hold is one hold, one notice
            _event(ledger, conn, current, target, 'node.held', reason=result['reason'], classification=result['class'])
    if result['class'] not in ('U1', 'U2', 'U3', 'U4'):
        return None
    parameters = {'plan': root['selector'], 'root': root['task_id'], 'contract_revision': root['approved']['revision'],
                  'contract_sha': sha, 'internal_revision': view['internal_revision'], 'node': nid,
                  'generation': view['nodes'][nid]['generation'], 'affected': sorted(affected),
                  'generations': {target: view['nodes'][target]['generation'] for target in sorted(affected)},
                  'reason_class': result['class'], 'requested_action': action}
    parameters['key'] = 'wfhold-' + content_hash(parameters)[:48]
    # Asking again about the same hold is the same request, whatever has been recorded since: answered or not, it is not asked twice.
    with ledger.transaction() as conn:
        asked = conn.execute('SELECT id FROM requests WHERE task_id=? AND request_key=?', (root['task_id'], parameters['key'])).fetchone()
    if asked: return ledger.request(asked['id'])
    held_by_finding = _finding_holds(ledger, root, view, affected)
    question = {'schema_version': 1,
        'question': 'Node ' + nid + ' needs a decision outside its current delegated action.',
        'reason': result['reason'], 'impact': 'Only ' + ', '.join(sorted(affected)) + ' is held; independent nodes may continue.',
        'options': [{'id': 'continue', 'label': 'Continue the affected work strictly inside the existing grant'},
                    {'id': 'stop', 'label': 'Close this root and retain its evidence'}],
        'recommendation': 'continue'}
    if held_by_finding:
        # `continue` runs the held work inside the existing grant. It grants nothing, and finding(s) hold this work, so it could not move it: it is not offered.
        question.update(impact=question['impact'] + ' Finding ' + ', '.join(held_by_finding) + ' giữ phần việc này cho đến khi có bản sửa đã được phép.',
                        options=[{'id': 'amend_plan', 'label': 'Sửa hợp đồng để giao đúng quyền này (bản mới, chủ sở hữu duyệt), rồi đi tiếp'},
                                 {'id': 'stop', 'label': 'Close this root and retain its evidence'}],
                        recommendation='amend_plan')
    card, deadline = _hold_card(ledger, root, view, nid, sorted(affected), action, result, decision, ctx, question)
    parameters.update(card=card, decide_by_deadline=deadline)
    return ledger.create_request(root['task_id'], parameters['key'],
                                 dict(question, action={'type': 'v2.workflow_hold', 'parameters': parameters}))


def _finding_holds(ledger, root, view, affected):
    """The open findings that would keep `affected` from resuming: the rule resume_held applies, so a question can say what an answer can do."""
    if not namespaces.has_capability(root, 'finding-register'): return []
    from . import findings
    nodes = {node['id']: node for node in view['definition']['nodes']}
    paths = [path for nid in affected for path in nodes[nid]['read'] + nodes[nid]['write']]
    held = []
    for finding in findings.list_findings(ledger, root['selector'], task_id=root['task_id'], open_only=True):
        scope = finding.get('scope') or {}
        if finding.get('node') in affected or dependency_core.owned_overlap(paths, scope.get('read', []) + scope.get('write', [])):
            held.append(finding['id'])
    return held


def _hold_card(ledger, root, view, nid, affected, action, result, decision, ctx, question):
    """T17c [E4] (HD-08): the hold request is ONE decision card in the cards.CARD_FIELDS shape - problem, options, recommendation,
    evidence, scope, decide_by - plus the decide-by deadline. Evidence: a content-addressed blob naming what produced the hold (the
    requested action, its HD-05 decision record, the first node.held event of each held node at this generation, the node's attempt,
    artifact and receipts), followed by the node's own receipt blobs. Every value is stable for the same hold, so asking again yields
    byte-identical content (the same request). The deadline is the root's sealed deadline (budget_core, via ip.ceilings) minus the
    upper execution estimate of the held nodes; it is never later than the root deadline and never invented."""
    from . import cards
    import datetime as dt
    with ledger.transaction() as conn:
        held = {}
        for target in affected:
            row = conn.execute("SELECT min(seq) AS seq FROM events WHERE task_id=? AND kind='node.held' AND json_extract(payload,'$.node')=? "
                               "AND json_extract(payload,'$.generation')=? AND json_extract(payload,'$.internal_revision')=?",
                               (root['task_id'], target, view['nodes'][target]['generation'], view['internal_revision'])).fetchone()
            if row and row['seq'] is not None: held[target] = row['seq']
    record = view['nodes'][nid]
    receipts = [record[k] for k in ('receipt', 'verification_receipt') if isinstance(record.get(k), str) and re.fullmatch(r'[0-9a-f]{64}', record[k])]
    store = Snapshots(ledger.state_root)
    blob = store.blob(canonical({'kind': 'workflow-hold-evidence', 'root': root['task_id'], 'plan': root['selector'], 'node': nid,
        'generation': record['generation'], 'internal_revision': view['internal_revision'], 'contract_sha': view['contract_sha'],
        'reason_class': result['class'], 'reason': result['reason'], 'requested_action': action, 'decision': decision,
        'hold_events': held, 'affected': affected, 'attempt': record.get('attempt'), 'artifact': record.get('artifact'),
        'retained_candidate': record.get('retained_candidate'), 'receipts': receipts}).encode())
    nodes = {item['id']: item for item in view['definition']['nodes']}
    reserved = sum(nodes[target]['estimate_seconds'][1] for target in affected if target in nodes)
    root_deadline = ctx.get('deadline')
    if root_deadline:
        at = (dt.datetime.fromisoformat(root_deadline) - dt.timedelta(seconds=reserved)).isoformat()
        basis = ('root deadline (sealed budget) minus the upper execution estimate of the held nodes ' + ', '.join(affected)
                 + f' ({reserved} s); after it the held work cannot finish inside the approved deadline')
    else:
        at, basis = None, 'the root has no approved deadline; decide before ' + nid + ' resumes'
    deadline = {'at': at, 'root_deadline': root_deadline, 'reserved_execution_seconds': reserved, 'basis': basis}
    card = cards.validate_card({'problem': question['question'], 'options': question['options'],
        'recommendation': [question['recommendation']], 'evidence': [blob, *receipts],
        'scope': (question['impact'] + ' Reason ' + str(result['class']) + ': ' + result['reason'])[:300],
        'decide_by': 'milestone:' + nid, 'parts': [{'id': nid}]}, ledger)
    return card, deadline


def resume_held(ledger, selector, *, request_id, request_revision, contract_sha, generations, conn=None):
    """Apply an actual typed continue answer; never replay an unknown attempt."""
    if conn is None:
        with ledger.transaction(write=True) as connection:
            return resume_held(ledger, selector, request_id=request_id, request_revision=request_revision,
                               contract_sha=contract_sha, generations=generations, conn=connection)
    root, contract, sha = ip.context(ledger, conn, selector, 'sequential-engine')
    request = conn.execute('SELECT * FROM requests WHERE id=? AND task_id=?', (request_id, root['task_id'])).fetchone()
    if not request or request['revision'] != request_revision or request['state'] != 'answered':
        raise LedgerError('A current answered workflow request is required.')
    question, answer = json.loads(request['payload']), json.loads(request['answer'])
    action = question['action']; params = action['parameters']
    provenance = answer.get('provenance', {})
    if (action['type'] != 'v2.workflow_hold' or answer['choice'] != 'continue'
            or provenance.get('decided_by') != 'user' or provenance.get('by') != 'user'):
        raise LedgerError('Only the recorded owner continue answer can resume this workflow hold.')
    view = state(ledger, root['selector'], conn)
    if (sha != contract_sha or params.get('contract_sha') != sha or params.get('root') != root['task_id']
            or params.get('contract_revision') != root['approved']['revision']
            or params.get('internal_revision') != view['internal_revision'] or params.get('generations') != generations):
        raise LedgerError('The root contract/internal revision or held generations changed after the question.')
    affected = params['affected']
    nodes = {node['id']: node for node in view['definition']['nodes']}
    if set(generations) != set(affected): raise LedgerError('The answer must identify exactly the affected held scope.')
    ctx = ip.ceilings(ledger, conn, root)
    for nid in affected:
        if (nid not in nodes or view['nodes'][nid]['generation'] != generations[nid]
                or view['nodes'][nid]['phase'] != 'held'):
            raise LedgerError('A held node generation is stale or has already resumed.')
        if nodes[nid]['write'] and authority.covers(authority.effective(contract), {'edit': True, 'paths': nodes[nid]['write']}):
            raise LedgerError('The resumed node exceeds its original root grant.')
        attempt = view['nodes'][nid].get('attempt')
        if attempt:
            status = conn.execute('SELECT status FROM attempts WHERE id=?', (attempt,)).fetchone()
            if not status or status['status'] != 'settled':
                raise LedgerError('Reconcile the active/unknown attempt before resuming; an answer cannot reset it.')
    if sum(nodes[nid]['budget_calls'] for nid in affected) > ctx['remaining_calls'] or sum(nodes[nid]['estimate_seconds'][1] for nid in affected) > ctx['remaining_seconds']:
        raise LedgerError('The held work does not fit its remaining original budget/deadline.')
    holding = _finding_holds(ledger, root, view, affected)
    if holding:
        raise LedgerError('Finding ' + ', '.join(holding) + ' still holds the affected work, and continue grants nothing: it cannot run a repair. '
                          'Delegate the action through an approved amendment, or stop. Nothing was recorded.')
    for nid in affected:
        _event(ledger, conn, view, nid, 'node.resumed', request_id=request_id, request_revision=request_revision,
               grants_authority=False, original_unauthorized_action_executed=False)
    return {'affected': list(affected), 'contract_sha': sha, 'internal_revision': view['internal_revision'],
            'generations_before': dict(generations), 'generations_after': {nid: generations[nid] + 1 for nid in affected},
            'grants_authority': False}


def verification_ready(ledger, selector):
    view = state(ledger, selector)
    if (view['root_status'] != 'approved' or view['unknown_blockers'] or finding_gate(view) or view.get('failed_blockers') or not view['definition'] or view['definition_contract_sha'] != view['contract_sha'] or
            not any(node['integration'] for node in view['definition']['nodes'])):
        return False
    if not all(_rank(record) >= STATES['verified'] for record in view['nodes'].values()): return False
    for node in view['definition']['nodes']:
        inputs = view['nodes'][node['id']]['inputs']
        if set(inputs) != {edge['node'] for edge in node['depends']}: return False
        for source, observed in inputs.items():
            if any(observed[key] != view['nodes'][source][key] for key in ('artifact', 'generation')): return False
    return True


def handoff_evidence(ledger, selector):
    """Read validated durable handoff evidence, without hashing or writing the project.

    This is evidence at the recorded snapshot, not a live acceptance authorization.
    root_ready additionally checks the current project before accepting.
    """
    if not verification_ready(ledger, selector): return None
    view = state(ledger, selector)
    from . import policy_epoch
    with ledger.transaction() as conn:
        row = conn.execute("SELECT seq,payload FROM events WHERE task_id=? AND kind='workflow.handoff' ORDER BY seq DESC LIMIT 1", (view['root'],)).fetchone()
        epoch = policy_epoch.seq(conn, view['root'])
    if row is None: return None
    # review of dev22 (P1): a handoff made before the policy epoch of a root that is not accepted is not evidence any more; root_ready refuses
    # it and the handoff runs again (never returned as idempotent)
    if view['root_status'] not in ('accepted', 'closed') and not policy_epoch.fresh(row['seq'], epoch): return None
    try:
        proof = json.loads(Snapshots(ledger.state_root).read_blob(json.loads(row['payload'])['receipt']))
        integration = next(node for node in view['definition']['nodes'] if node['integration'])
        record = view['nodes'][integration['id']]
        if (proof.get('kind') != 'workflow-handoff-receipt' or proof.get('root') != view['root']
                or proof.get('contract_sha') != view['contract_sha'] or proof.get('internal_revision') != view['internal_revision']
                or proof.get('integration_artifact') != record['artifact'] or proof.get('generation') != record['generation']
                or proof.get('node') != integration['id'] or proof.get('child') != record['child']):
            return None
        from ..common_handoff import receipt_valid
        if not receipt_valid(ledger,proof,record): return None
        return proof
    except (OSError, ValueError, KeyError, StopIteration):
        return None


def root_ready(ledger, selector, artifact=None):
    """Final acceptance needs durable handoff AND the current delivered working tree."""
    proof = handoff_evidence(ledger, selector)
    if not proof: return False
    from .verifiers import command
    try:
        # Observing already delivered work is not admission of new work: acceptance sets no root limit and keeps the finite snapshot budget. A door that does
        # admit work (handoff, verdict) calls this inside its own snapshot_limits(deadline), and that bound stays in force here.
        observed = command.artifact_sha(ledger.project)
        return proof.get('delivered_artifact') == observed and (artifact is None or artifact == observed)
    except command.SnapshotFailed:
        raise                         # retain the actual diagnostic, not "not verified"
    except (OSError, ValueError, KeyError, StopIteration):
        return False
