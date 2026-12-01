"""Project parallel handoffs from the selected ledger and its content-addressed store."""
import json
import re

from ..ledger import LedgerError, content_hash
from ..snapshots import Snapshots, bytes_hash, check_alone, scoped_path
from . import tracking, tracking_text
from .diagnostics import redact
from .tracking_activity_diff import MAX_TEXT, _diff

MAX_UNITS = 12
MAX_ROUNDS = 12
MAX_RECORD = 128 * 1024
VERDICTS = {'PASS', 'FAIL', 'INCONCLUSIVE'}
COMMIT = re.compile(r'[0-9a-f]{40}(?:[0-9a-f]{24})?')
SESSION = re.compile(r'[a-zA-Z0-9_-]{1,128}')


def _matches(value, pattern):
    return isinstance(value, str) and bool(pattern.fullmatch(value))


def _record(raw):
    if not isinstance(raw, (str, bytes)) or len(raw) > MAX_RECORD:
        return {}
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (ValueError, RecursionError):
        return {}


def _matches_fields(record, **fields):
    return isinstance(record, dict) and all(record.get(k) == v for k, v in fields.items())


def _text(raw):
    return tracking.clean(redact(raw)[0], 4500) if isinstance(raw, str) else None


class _Evidence:
    """Read only the specific ledger-pinned blob or manifest, with a per-request bound."""
    def __init__(self, state_root):
        self.root = Snapshots(state_root).root
        self.manifests = {}

    def _read(self, key, manifest=False, limit=MAX_RECORD):
        if not _matches(key, tracking.HEX64):
            return None
        path = self.root / ('manifests' if manifest else 'blobs') / (key + '.json' if manifest else key)
        try:
            if path.resolve() != path or path.stat().st_size > limit:
                return None
            with path.open('rb') as stream:
                check_alone(stream.fileno(), path, 'Tracking handoff')
                raw = stream.read(limit + 1)
            if len(raw) <= limit and (manifest or bytes_hash(raw) == key):
                return raw
        except (OSError, RuntimeError, LedgerError):
            pass
        return None

    def document(self, key):
        return _record(self._read(key))

    def files(self, key):
        if not _matches(key, tracking.HEX64):
            return {}
        if key not in self.manifests:
            manifest = _record(self._read(key, manifest=True))
            files = manifest.get('files')
            try:
                valid = manifest.get('version') == 1 and isinstance(files, dict) and content_hash(manifest) == key
            except (ValueError, RecursionError):
                valid = False
            self.manifests[key] = files if valid else {}
        return self.manifests[key]

    def file_text(self, key):
        raw = self._read(key, limit=MAX_TEXT * 4)
        try:
            return raw.decode('utf-8') if raw is not None else None
        except UnicodeDecodeError:
            return None


def _file_hash(files, path):
    item = files.get(path)
    return item.get('working') if isinstance(item, dict) else None


def _latest(conn, task_id):
    row = conn.execute("""SELECT CASE WHEN length(payload)<=? THEN payload END,created_at
                          FROM events WHERE task_id=? AND kind='workflow.checkpoint'
                          ORDER BY seq DESC LIMIT 1""", (MAX_RECORD, task_id)).fetchone()
    return (_record(row[0]), row[1]) if row else ({}, None)


def _attempt(conn, task, attempt):
    row = conn.execute("""SELECT CASE WHEN length(operation)<=? THEN operation END
                          FROM attempts WHERE task_id=? AND id=? AND status='settled'
                          AND CASE WHEN json_valid(result) THEN json_extract(result,'$.exit_code')=0 END""",
                       (MAX_RECORD, task, attempt)).fetchone()
    return _record(row[0]) if row else {}


def _worker_attempt(conn, task, provider, path):
    """Report the last recorded launch for this exact implementation unit."""
    row = conn.execute("""
        SELECT id,status,charged,CASE WHEN length(result)<=? THEN result END AS result
          FROM attempts WHERE task_id=? AND CASE WHEN length(operation)<=? AND json_valid(operation) THEN
              json_extract(operation,'$.unit')=? AND json_extract(operation,'$.provider')=?
              AND json_extract(operation,'$.stage')='artifact-implementation'
              AND json_type(operation,'$.owned')='array' AND json_array_length(operation,'$.owned')=1
              AND json_extract(operation,'$.owned[0]')=? END
         ORDER BY rowid DESC LIMIT 1
    """, (MAX_RECORD, task, MAX_RECORD, 'work:' + provider, provider, path)).fetchone()
    if not row:
        return {}
    status = row['status']
    if status == 'settled':
        result = _record(row['result'])
        code = result.get('exit_code')
        if not row['charged']:
            status = 'not_started'
        elif result.get('tree_stopped') is True and type(code) is int:
            status = 'returned' if code == 0 else 'failed'
        else:
            status = 'unknown'
    return {'attempt_id': row['id'], 'attempt_status': status}


def _event(job, kind, actor, to, time, title, **fields):
    suffix = fields.get('path') or ''
    return dict(id=f'{job}:{kind}:{suffix}', job_id=job, kind=kind, actor=actor,
                to=to, time=time, title=title, **fields)


def _worker(conn, store, root, output, final):
    path, provider = output.get('file'), output.get('provider')
    sha, key, attempt = output.get('file_sha256'), output.get('receipt_blob'), output.get('attempt')
    if not _matches(sha, tracking.HEX64) or not isinstance(attempt, str):
        return None
    receipt = store.document(key)
    op = _attempt(conn, root, attempt)
    if not (_matches_fields(receipt, root_task=root, provider=provider, attempt=attempt, exit_code=0,
                            candidate_path=path, candidate_blob=sha, candidate_sha256=sha, operation=op)
            and _matches_fields(op, provider=provider, owned=[path], unit=output.get('stage'))):
        return None
    before = _file_hash(store.files(output.get('base')), path)
    if not (_matches(before, tracking.HEX64) and before == receipt.get('from_sha256') == op.get('base_sha256')
            and _file_hash(store.files(output.get('revision')), path) == sha
            and _file_hash(final, path) == sha):
        return None
    left, right = store.file_text(before), store.file_text(sha)
    patch = _diff(path, left, right) if left is not None and right is not None else None
    return _event(root, 'work', provider.capitalize(), 'Claude', receipt.get('ended_at'), 'Đã sửa ' + path,
                  path=path, sha=sha, diff=patch, receipt=key, detail=_text(output.get('summary')),
                  attempt=attempt, started_at=receipt.get('started_at'))


def _first_review(store, root, commit, lead, config, pins, assignment, qa, work, snapshot):
    packet_key = config.get('packet_sha256')
    if not _matches(packet_key, tracking.HEX64) or pins.get('packet.json') != packet_key:
        return False
    packet = store.document(packet_key)
    if 'files' in packet:
        files, manifest = packet['files'], store.files(snapshot)
        if not isinstance(files, dict) or files.keys() != manifest.keys():
            return False
        for path, text in files.items():
            if not isinstance(text, str):
                return False
            try:
                if bytes_hash(text.encode('utf-8')) != _file_hash(manifest, path):
                    return False
            except UnicodeEncodeError:
                return False
    worker_keys = config.get('worker_receipts')
    if not (isinstance(worker_keys, list) and len(worker_keys) == len(work) and all(_matches(k, tracking.HEX64) for k in worker_keys)
            and _matches_fields(packet, task=root, commit=commit, lead_session=lead)
            and _matches_fields(assignment, action='dispatch_qa', packet_sha256=packet_key, receipt_sha256=worker_keys)
            and _matches_fields(qa, original_task=root, lead_session=lead, packet_sha256=packet_key,
                                assignment_sha256=pins.get('assignment.json'), receipt_sha256=worker_keys)):
        return False
    # The QA packet names packaged receipts, while the implementation checkpoint names
    # their inner blobs. Link both through attempt, provider, file and candidate digest.
    refs = qa.get('receipts')
    packets = packet.get('receipts')
    if not isinstance(refs, list) or not isinstance(packets, list) or len(refs) != len(work) or len(packets) != len(work):
        return False
    for key, ref, packet_ref in zip(worker_keys, refs, packets):
        if not isinstance(ref, dict) or not isinstance(packet_ref, dict):
            return False
        event = work.get(ref.get('file')) if isinstance(ref.get('file'), str) else None
        if not event:
            return False
        provider = event['actor'].lower()
        if not (_matches_fields(ref, receipt_sha256=key, provider=provider, attempt=event['attempt'], source_sha256=event['sha'])
                and _matches_fields(packet_ref, sha256=key, provider=provider, attempt=event['attempt'])
                and _matches_fields(packet_ref.get('body'), root_task=root, receipt_blob=event['receipt'],
                                    candidate_path=event['path'], candidate_sha256=event['sha'])):
            return False
    return len({ref['file'] for ref in refs}) == len(work)


def _round(conn, store, row, chain, lead, work, snapshot, prior):
    job, at, config = row[0], row[1], _record(row[2])
    root, commit = chain['root_id'], chain['commit']
    recheck = config.get('implementation_task') == root
    if config.get('lead_session') != lead or config.get('commit' if recheck else 'merged_commit') != commit:
        return
    # A newer matching round supersedes the headline immediately, including when its
    # result cannot be authenticated. Keep earlier receipts visible as history.
    ck, recorded_at = _latest(conn, job)
    chain.update(latest_verdict=None, lead_ack=False, latest_status='unavailable' if ck or recorded_at else 'pending',
                 updated_at=recorded_at or at)
    if not _matches_fields(ck, snapshot=snapshot, candidate_commit=commit):
        return
    pins = ck.get('lab_receipts')
    if not isinstance(pins, dict):
        return
    key = pins.get('qa-reply.json' if recheck else 'qa-result.json')
    qa, assignment = store.document(key), store.document(pins.get('assignment.json'))
    session = qa.get('session')
    if not (_matches(session, SESSION) and session != lead and _matches_fields(qa, job=job, commit=commit)
            and assignment.get('commit') == commit):
        return
    if recheck:
        prev = config.get('prior_qa_task')
        previous = prior.get(prev) if isinstance(prev, str) else None
        if not (previous and previous == (config.get('prior_qa_receipt_sha256'), session) and config.get('qa_session') == session
                and _matches_fields(assignment, action='reassign_qa', prior_qa_sha256=previous[0], qa_session=session, lead_session=lead)):
            return
        review = qa.get('decision')
        attempt = qa.get('attempt')
        if not isinstance(review, dict) or review.get('commit') != commit or ck.get('qa_attempt') != attempt:
            return
    else:
        if not _first_review(store, root, commit, lead, config, pins, assignment, qa, work, snapshot):
            return
        review = qa
        attempts = ck.get('qa_attempts')
        final = attempts.get('verdict') if isinstance(attempts, dict) else None
        attempt = final.get('attempt_id') if isinstance(final, dict) else None
    op = _attempt(conn, job, attempt) if isinstance(attempt, str) else {}
    if not _matches_fields(op, session=session, commit=commit, assignment_sha256=pins.get('assignment.json')):
        return
    if recheck and op.get('input_sha256') and op['input_sha256'] != qa.get('input_sha256'):
        return
    verdict = review.get('verdict')
    if not isinstance(verdict, str) or verdict not in VERDICTS or verdict != ck.get('qa_verdict'):
        return
    chain['child_ids'].append(job)
    events = chain['events']
    events.append(_event(job, 'qa_dispatch', 'Claude', 'QA', assignment.get('assigned_at') or at,
                         'Giao lại cho cùng phiên QA' if recheck else 'Giao bản ghép để QA kiểm tra',
                         sha=commit, receipt=pins['assignment.json'], session=lead, detail=_text(assignment.get('assignment'))))
    events.append(_event(job, 'qa', 'QA', 'Claude', qa.get('ended_at') or qa.get('timestamp'),
                         'QA trả kết quả · ' + verdict, sha=commit, receipt=key, session=session,
                         verdict=verdict, detail=_text(review.get('summary'))))
    prior[job] = (key, session)
    chain.update(latest_verdict=verdict, latest_status='recorded')
    ack = store.document(pins.get('lead-return.json'))
    if (isinstance(ck.get('lead_decision'), str) and ck['lead_decision']
            and _matches_fields(ack, status='received', commit=commit, session=lead, qa_session=session,
                                qa_result_sha256=key, decision=ck['lead_decision'])):
        chain['lead_ack'] = True
        events.append(_event(job, 'lead', 'Claude', None, ack.get('acknowledged_at'),
                             'Đã nhận kết quả QA · ' + verdict, sha=commit, receipt=pins['lead-return.json'],
                             session=lead, verdict=verdict, detail=_text(ack.get('summary'))))


def localize(chain):
    """The titles of the chain's events in this view's language (unchanged in Vietnamese). `project` builds them in Vietnamese, so that the
    chain hashes the same in both languages; paths and verdict codes stay."""
    if not tracking_text.en():
        return
    word = tracking_text.t
    for event in chain['events']:
        kind = event['kind']
        if kind == 'work':
            event['title'] = word('Đã sửa ') + event['path']
        elif kind == 'dispatch':
            event['title'] = word('Giao phần việc ') + event['path']
        elif kind == 'qa':
            event['title'] = word('QA trả kết quả · ') + event['verdict']
        elif kind == 'lead':
            event['title'] = word('Đã nhận kết quả QA · ') + event['verdict']
        else:                                   # merge, qa_dispatch: a fixed sentence
            event['title'] = word(event['title'])


def project(conn, state_root, root, project_id):
    """Recognize a native parallel execution; ordinary tasks retain the existing projection."""
    if (conn.execute('PRAGMA user_version').fetchone()[0] < 2
            or 'configuration' not in {r[1] for r in conn.execute('PRAGMA table_info(executions)')}):
        return None
    row = conn.execute("""SELECT CASE WHEN length(e.configuration)<=? THEN e.configuration END,t.created_at
                          FROM executions e JOIN tasks t ON t.id=e.task_id WHERE t.id=? AND t.project_id=?""",
                       (MAX_RECORD, root, project_id)).fetchone()
    if not row:
        return None
    cfg = _record(row[0])
    units, lead = cfg.get('units'), cfg.get('external_lead_session')
    if (not isinstance(units, list) or not 1 <= len(units) <= MAX_UNITS or not _matches(lead, SESSION)
            or not _matches_fields(cfg.get('profile'), provider='claude')):
        return None
    chain = dict(root_id=root, commit=None, events=[], child_ids=[], latest_verdict=None, lead_ack=False)
    assigned = {}
    has_attempts = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone()
    for unit in units:
        if not isinstance(unit, dict):
            return None
        provider = unit.get('provider')
        try:
            path = scoped_path(unit.get('file'))
        except LedgerError:
            return None
        if not isinstance(provider, str) or provider not in ('kiro', 'codex', 'claude') or path in assigned:
            return None
        assigned[path] = provider
        chain['events'].append(_event(root, 'dispatch', 'Claude', provider.capitalize(), row[1],
                                      'Giao phần việc ' + path, path=path, session=lead,
                                      time_source='recorded', detail=_text(unit.get('assignment')),
                                      **(_worker_attempt(conn, root, provider, path) if has_attempts else {})))

    ck, at = _latest(conn, root)
    snapshot = ck.get('snapshot')
    store = _Evidence(state_root)
    final = store.files(snapshot)
    outputs = ck.get('outputs')
    if (not final or not isinstance(outputs, list) or len(outputs) > MAX_UNITS
            or not has_attempts):
        return chain
    work = {}
    for output in outputs:
        if not isinstance(output, dict):
            continue
        path = output.get('file')
        if isinstance(path, str) and path in assigned and assigned[path] == output.get('provider') and path not in work:
            event = _worker(conn, store, root, output, final)
            if event:
                work[path] = event
                chain['events'].append(event)
    pins = ck.get('lab_receipts')
    commit = pins.get('merge_commit') if isinstance(pins, dict) else None
    if (not _matches(commit, COMMIT) or len(outputs) != len(work) or len(work) != len(assigned)
            or not _matches(pins.get('merge_receipt_sha256'), tracking.HEX64)):
        return chain
    chain['commit'] = commit
    chain['events'].append(_event(root, 'merge', 'OneCrew', None, at, 'Đã ghép kết quả của các worker',
                                  sha=commit, receipt=pins['merge_receipt_sha256'], time_source='recorded'))
    rows = conn.execute("""SELECT t.id,t.created_at,e.configuration FROM tasks t JOIN executions e ON e.task_id=t.id
                           WHERE t.project_id=? AND CASE WHEN length(e.configuration)<=? AND json_valid(e.configuration)
                              THEN json_extract(e.configuration,'$.original_task')=? OR json_extract(e.configuration,'$.implementation_task')=? END
                           ORDER BY t.created_at,t.id LIMIT ?""", (project_id, MAX_RECORD, root, root, MAX_ROUNDS + 1)).fetchall()
    prior = {}
    for row in rows[:MAX_ROUNDS]:
        _round(conn, store, row, chain, lead, work, snapshot, prior)
    if len(rows) > MAX_ROUNDS:
        chain.update(truncated=True, latest_verdict=None, lead_ack=False, latest_status='unavailable')
    return chain
