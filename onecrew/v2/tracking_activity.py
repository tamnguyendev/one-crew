"""A read-only activity stream for an existing v1 job in the selected ledger."""
import datetime as dt
import json
from pathlib import PureWindowsPath

from .. import budget_core
from ..ledger import LedgerError, content_hash
from ..snapshots import Snapshots
from . import namespaces, report, tracking, tracking_activity_diff, tracking_text
from .diagnostics import redact


ITEM_LIMIT = 80
CHECKPOINT_LIMIT = 160
PROVIDERS = {'claude': 'Claude', 'codex': 'Codex', 'kiro': 'Kiro'}


def _display(value, limit):
    if not isinstance(value, str):
        return None
    return tracking.clean(redact(value)[0], limit)


def execution_state(conn, task_id, checkpoint):
    """Match job status, including a cancelled shared goal and a pending owner request."""
    row = None
    if conn.execute('PRAGMA user_version').fetchone()[0] >= 2:
        row = conn.execute('SELECT status, cancel_requested FROM executions WHERE task_id=?', (task_id,)).fetchone()
    if row is None:
        pending = conn.execute("SELECT 1 FROM requests WHERE task_id=? AND state='pending' LIMIT 1",
                               (task_id,)).fetchone()
        return 'waiting' if pending else 'queued'
    status = row['status']
    if row['cancel_requested']:
        status = budget_core.cancellation_status(task_id, row, {'goal': budget_core.group(conn, task_id)})
    if checkpoint.get('waiting_reason') and status not in ('cancelling', 'cancelled', 'completed', 'failed', 'paused'):
        return 'waiting'
    return status


def _assignments(conn, task):
    items = []
    assignee = PROVIDERS.get(task['provider'], _display(task['provider'], 60))
    if task['goal']:
        items.append({'kind': 'assignment', 'id': 'assignment:' + task['id'], 'at': task['created_at'],
                      'actor': 'OneCrew', 'worker': assignee, 'status': 'recorded',
                      'summary': tracking_text.t('Giao việc cho ') + assignee if assignee else tracking_text.t('Giao việc theo hợp đồng'),
                      'detail': _display(task['goal'], 1400), 'source': _display(task['authority'], 200)})

    # These are attributed task notes. A provenance string identifies who the note credits, not an authenticated session.
    rows = conn.execute("""SELECT seq, created_at, json_extract(payload, '$.summary') AS note,
                                  json_extract(payload, '$.provenance.source') AS actor
                           FROM events WHERE task_id=? AND kind='entry.note'
                             AND json_extract(payload, '$.kind')='decision'
                             AND lower(json_extract(payload, '$.provenance.source')) IN ('claude','codex','kiro')
                           ORDER BY seq DESC LIMIT ?""", (task['id'], ITEM_LIMIT + 1))
    for row in rows:
        if isinstance(row['note'], str) and row['note']:
            item = {'kind': 'assignment', 'id': 'decision:' + str(row['seq']), 'at': row['created_at'],
                          'actor': PROVIDERS[row['actor'].lower()], 'summary': _display(row['note'], 240),
                          'detail': _display(row['note'], 1400), 'status': 'recorded', 'source': 'entry.note'}
            if item['actor'] == 'Claude':
                item['_note_sha256'] = tracking_activity_diff.text_hash(row['note'])
            items.append(item)
    return items


def _worker_timeouts(conn, task_id):
    """Show a timeout once, and its subsequent actual launch even when resume was pressed repeatedly."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone():
        return [], False
    rows = conn.execute("""
        SELECT e.kind, e.created_at, a.id, json_extract(e.payload,'$.result.reason') AS reason,
               json_extract(e.payload,'$.result.seconds') AS seconds
          FROM events e JOIN attempts a ON a.task_id=e.task_id AND a.id=json_extract(e.payload,'$.id')
         WHERE e.task_id=? AND e.kind IN ('attempt.launched','attempt.settled')
           AND json_extract(a.operation,'$.stage')='owned'
         ORDER BY e.seq DESC LIMIT ?
    """, (task_id, ITEM_LIMIT * 2 + 1)).fetchall()
    items = []
    timed_out = None
    for row in reversed(rows):
        if row['kind'] == 'attempt.settled' and row['reason'] == 'timeout':
            timed_out = row['id']
            seconds = row['seconds']
            duration = tracking_text.t(' sau {seconds:.0f} giây').format(seconds=seconds) if isinstance(seconds, (float, int)) and seconds >= 1 else ''
            items.append({'id': 'timeout:' + timed_out, 'kind': 'timeout', 'actor': 'OneCrew', 'at': row['created_at'],
                          'attempt': timed_out, 'summary': tracking_text.t('Lượt gọi worker hết thời gian chờ') + duration})
        else:
            if row['kind'] == 'attempt.launched' and timed_out and timed_out != row['id']:
                items.append({'id': 'retry:' + row['id'], 'kind': 'retry', 'actor': 'OneCrew', 'at': row['created_at'],
                              'attempt': row['id'], 'summary': tracking_text.t('Đã khởi chạy lượt gọi tiếp theo trên cùng task')})
            timed_out = None
    return items, len(rows) > ITEM_LIMIT * 2


def _edit_result(store, key):
    result = tracking_activity_diff.receipt_result(store, key, 'edit')
    if result is None:
        return None
    path, sha = result.get('path'), result.get('sha256')
    if not isinstance(path, str) or not path or not isinstance(sha, str) or not tracking.HEX64.fullmatch(sha):
        return None
    if PureWindowsPath(path).anchor or '..' in PureWindowsPath(path).parts:
        return None
    return path, sha


def _edits(conn, task_id, state_root):
    # Receipt lists are cumulative. Associate each newly appended receipt with its first checkpoint and its worker;
    # repeated checkpoints (including budget pauses/resumes) must not create additional edits.
    predecessor = conn.execute("""SELECT seq FROM events WHERE task_id=? AND kind='workflow.checkpoint'
                                   ORDER BY seq DESC LIMIT 1 OFFSET ?""", (task_id, CHECKPOINT_LIMIT)).fetchone()
    floor = predecessor['seq'] if predecessor else -1
    rows = conn.execute("""
        WITH counts AS (
            SELECT seq, json_array_length(payload, '$.receipts') AS n
            FROM events WHERE task_id=? AND kind='workflow.checkpoint' AND seq>=?
        ), appends AS (
            SELECT seq, n, lag(seq) OVER (ORDER BY seq) AS prior,
                   coalesce(lag(n) OVER (ORDER BY seq), 0) AS previous FROM counts
        )
        SELECT e.seq, e.created_at, json_extract(e.payload, '$.worker.provider') AS actor,
               json_extract(r.value, '$.index') AS number, json_extract(r.value, '$.blob') AS blob, prior,
               CASE WHEN n=previous+1 AND json_extract(p.payload,'$.response.action')='edit'
                      AND json_extract(p.payload,'$.work.intent.action')='edit'
                    THEN json_extract(p.payload,'$.response.arguments') END AS arguments,
               json_extract(p.payload,'$.work.intent.arguments') AS intent_hash
        FROM appends JOIN events e ON e.seq=appends.seq LEFT JOIN events p ON p.seq=prior
             JOIN json_each(e.payload, '$.receipts') r
        WHERE appends.seq>? AND n > previous AND r.key >= previous AND json_extract(r.value, '$.action')='edit'
          AND json_extract(r.value, '$.successful')=1
        ORDER BY e.seq DESC, r.key DESC LIMIT ?""", (task_id, floor, floor, ITEM_LIMIT + 1))
    store = Snapshots(state_root)
    items = []
    for row in rows:
        provider = PROVIDERS.get(row['actor'], _display(row['actor'], 60)) or 'Worker'
        result = _edit_result(store, row['blob'])
        item = {'kind': 'edit', 'id': f"edit:{row['seq']}:{row['number']}", 'actor': provider,
                'at': row['created_at'], 'status': 'recorded', 'summary': tracking_text.t('Đã ghi nhận một lần sửa tệp')}
        if result:
            path, sha = result
            label = _display(path, 400)
            item.update(path=label, candidate=sha, summary=tracking_text.t('Đã sửa ') + label)
            patch = tracking_activity_diff.edit_diff(conn, store, row, path, sha)
            if patch:
                item['diff'] = patch
        else:
            item.update(status='evidence_unavailable', detail=tracking_text.t('Chưa đọc được biên nhận để xác định tệp và bản sửa.'))
        items.append(item)
    # The query takes the newest first (so LIMIT keeps them); hand them out oldest first: activity() orders by 'at' with a stable sort, and two
    # checkpoints written within one clock tick share that time.
    return items[::-1], bool(predecessor)


def _contract_link(conn, task_id, project_id):
    """TRANGV2: the contract (plan) page holding this job, from its sealed plan binding; None when no record binds it to a plan."""
    submitted = conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='task.submitted' ORDER BY seq LIMIT 1", (task_id,)).fetchone()
    task = conn.execute('SELECT payload FROM tasks WHERE id=?', (task_id,)).fetchone()
    try:
        binding = ((json.loads(submitted['payload']).get('plan_binding') if submitted else None)
                   or json.loads(task['payload']).get('plan_binding'))
        root = conn.execute('SELECT request_key FROM tasks WHERE id=? AND project_id=?', (binding['root_task_id'], project_id)).fetchone()
        selector = root['request_key']
        if not selector.startswith((namespaces.LEGACY, namespaces.NAMESPACED)):
            return None
        return {'plan': _display(namespaces.parse(selector)[0], 100), 'selector': selector, 'project_id': project_id}
    except (LedgerError, ValueError, TypeError, KeyError, AttributeError):
        return None


def activity(state_root, task_id, *, project_id=None):
    """Own one scoped read transaction, even when a live UI poll overlaps a writer."""
    from .tracking_activity_reviews import review_items
    from .tracking_activity_handoff import owner_action, summarize
    from . import tracking_activity_chain, tracking_parts

    reader = report._Reader(state_root)
    with reader.transaction() as conn:
        task = None
        if conn is not None:
            task = conn.execute("""SELECT id, project_id, project_path, request_key, created_at,
                        json_extract(payload,'$.title') AS title, json_extract(payload,'$.owned_execution.provider') AS provider,
                        json_extract(payload,'$.owned_execution.contract.goal') AS goal,
                        CASE WHEN json_extract(payload,'$.owned_execution.contract.authority.edit')=1
                                  AND json_array_length(payload,'$.owned_execution.contract.scope.paths')=1
                             THEN json_extract(payload,'$.owned_execution.contract.scope.paths[0]') END AS scope_path,
                        json_extract(payload,'$.owned_execution.contract.authorized_by.source') AS authority
                    FROM tasks WHERE id=? AND (? IS NULL OR project_id=?)""", (task_id, project_id, project_id)).fetchone()
        if task is None or task['request_key'].startswith((namespaces.LEGACY, namespaces.NAMESPACED)):
            raise LedgerError(tracking_text.t('Không có công việc này trong phạm vi đang xem.'))
        latest = conn.execute("""SELECT created_at, json_extract(payload,'$.phase') AS phase,
                                json_extract(payload,'$.waiting_reason') AS waiting_reason,
                                json_extract(payload,'$.verification') AS verification, json_extract(payload,'$.acceptance') AS acceptance
                            FROM events WHERE task_id=? AND kind='workflow.checkpoint' ORDER BY seq DESC LIMIT 1""",
                              (task_id,)).fetchone()
        checkpoint = dict(latest) if latest else {}
        status = execution_state(conn, task_id, checkpoint)
        action = owner_action(conn, task_id, checkpoint)
        last_event = conn.execute('SELECT created_at FROM events WHERE task_id=? ORDER BY seq DESC LIMIT 1',
                                  (task_id,)).fetchone()
        assignments = _assignments(conn, task)
        edits, earlier_checkpoints = _edits(conn, task_id, state_root)
        timeouts, earlier_attempts = _worker_timeouts(conn, task_id)
        items = assignments + edits + timeouts + review_items(conn, task_id, task['project_id'])
        chain = tracking_activity_chain.project(conn, state_root, task_id, task['project_id'])
        contract_link = _contract_link(conn, task_id, task['project_id'])
        run_part = tracking_parts.part_view(conn, task['request_key'], task['project_id'])      # TRANGTHAT: a part (or check) of a run
    if run_part:
        run_part['talk'] = [dict(said, text=_display(said['text'], 8000)) for said in run_part['talk']]
    unknown_time = dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    items.sort(key=lambda item: tracking._at(item['at']) or unknown_time)
    scope_path = task['scope_path']
    if not isinstance(scope_path, str) or PureWindowsPath(scope_path).anchor or '..' in PureWindowsPath(scope_path).parts:
        scope_path = None
    handoff = summarize(items, _display(task['title'], 180), status, checkpoint, action, _display(scope_path, 100))
    if chain:
        # Open tracking tabs compare the handoff on each poll. QA may update only a child task.
        handoff['chain_revision'] = content_hash(chain)
        tracking_activity_chain.localize(chain)     # TRANGEN: after the hash, which is a code value: the same in both languages
    truncated = earlier_checkpoints or earlier_attempts or len(items) > ITEM_LIMIT
    if len(items) > ITEM_LIMIT:
        initial = next((item for item in assignments if item['id'].startswith('assignment:')), None)
        recent = items[-ITEM_LIMIT:]
        items = [initial, *recent[1:]] if initial and initial not in recent else recent
    latest_times = [task['created_at'], last_event['created_at'] if last_event else None]
    if chain and chain.get('updated_at'):
        latest_times.append(chain['updated_at'])
    if items:
        latest_times.append(items[-1]['at'])
    updated = max(latest_times, key=lambda stamp: tracking._at(stamp) or unknown_time)
    return tracking.outward({'task_id': task_id, 'project_id': task['project_id'], 'title': _display(task['title'], 180),
                             'project_name': _display(PureWindowsPath(task['project_path'] or '').name, 100) or '',   # the folder name only, never the path
                             'execution': status, 'handoff': handoff, 'checkpoint': checkpoint.get('phase'), 'waiting_reason': checkpoint.get('waiting_reason'),
                             'verification': checkpoint.get('verification') or 'pending',
                             'acceptance': checkpoint.get('acceptance') or 'not_requested', 'updated_at': updated,
                             'items': items, 'truncated': truncated, **({'chain': chain} if chain else {}), 'contract_link': contract_link,
                             **({'run_part': run_part} if run_part else {})})
