"""Where a tracked root stands, in the owner's words, from the sources tracking.py already reads (UX of 13/11).

One place decides the stage shown on the page: the browser renders `situation`, it does not derive a stage of its own. Every field is built from
the ledger values `tracking._item` already holds (plan state, milestone views, verdict runs, engine view, attempts, requests, acceptance); nothing
here reads a new source, writes anything or guesses:

* `stage` / `label`   the phase of the work (Chưa bắt đầu, Đang thực hiện, Chờ kiểm, Cần sửa, Chờ nghiệm thu, Hoàn tất, plus Đã dừng, Đã đóng,
                      Chưa xác định). It is not the activity: "Đang thực hiện" with nothing running says so in `activity`.
* `reason`            why it is in that stage, one short sentence.
* `next` / `next_by`  the next step and who takes it when a source names them; without one `next_by` is None and `next_by_text` says
                      "Chưa có thông tin người xử lý". A failed check never becomes "AI đang sửa".
* `activity`          what the ledger shows running now (an attempt, a verdict run), or that nothing runs. No decision for the owner is
                      never "everything progresses".
* `milestones`        "đạt x/y mốc": a count of milestones, never a percentage of the work.

`milestone_checks` lists every milestone of the current contract with its checks (verdict runs and recorded verdicts) and their sourced
times, for the Tiến độ tab of a root without an engine. A check's time is the verifier run (run_started -> receipt), not development time;
a gap between two checks is not a wait.
"""
import datetime as dt

from . import tracking_text

STAGES = {'todo': 'Chưa bắt đầu', 'doing': 'Đang thực hiện', 'check': 'Chờ kiểm', 'fix': 'Cần sửa', 'accept': 'Chờ nghiệm thu',
          'done': 'Hoàn tất', 'stopped': 'Đã dừng', 'closed': 'Đã đóng', 'unknown': 'Chưa xác định'}
NO_HANDLER = 'Chưa có thông tin người xử lý'
OWNER = 'Bạn'
CHECKER = 'Bộ kiểm OneCrew'
NOTHING_RUNS = 'Không có lượt chạy hay lần kiểm nào đang diễn ra trong sổ.'
MILESTONE_STATES = {'passed': 'Đạt', 'failed': 'Không đạt', 'recheck': 'Cần kiểm lại', 'checking': 'Đang kiểm', 'pending': 'Chưa kiểm',
                    'stopped': 'Đã dừng', 'inconclusive': 'Chưa kết luận', 'unknown': 'Chưa xác định bản hiện tại'}
# #58: the words of a stage that says more than its column (the stage key stays one of STAGES, so filters and lanes do not change)
LABELS = {'inconclusive': 'Chưa kết luận', 'recheck': 'Cần kiểm lại', 'unknown': 'Chưa xác định bản hiện tại', 'owner_try': 'Chờ bạn thử và nghiệm thu'}
CURRENT_UNKNOWN = 'Chưa xác định bản hiện tại của dự án (không đọc được thư mục dự án), nên lần đạt này chưa được tính'
STOP_WORDS = (('max_repairs_total exceeded', 'đã dùng hết tổng số lượt sửa của cả việc'), ('max_repairs exceeded', 'đã dùng hết lượt sửa mà vẫn không đạt'),
              ('max_stuck reached', 'không đạt nhiều lần liên tiếp trên cùng một bản'))
# #58: what is known of the result shown on the task page (`validity`), in the owner's words
VALIDITY = {'valid': 'Còn đúng với bản hiện tại', 'accepted': 'Đã nghiệm thu', 'recheck': 'Cần kiểm lại', 'inconclusive': 'Chưa kết luận',
            'failed': 'Không đạt', 'unknown': 'Chưa xác định', 'not_compared': 'Đạt theo lần kiểm đã ghi; chưa so với bản hiện tại', 'none': 'Chưa có kết quả kiểm'}
OWNER_STEPS = {'amend_grant': 'Quyết định có sửa hợp đồng để cho phép bàn giao vào dự án hay không',
               'owner_decision': 'Quyết định sau khi dừng: duyệt bản sửa để đi tiếp, hoặc kết thúc',
               'read_plan': 'Đọc kế hoạch và quyết định bước tiếp theo'}
RUN_KINDS = ('verdict.run_started', 'verdict.receipt_issued', 'verdict.run_abandoned', 'verdict.recorded')
# UIMOCK rev 9: the reasons plan.milestone_views writes in English, in the owner's words on the card (the path a reason names stays in plan show)
STALE_WORDS = (('the program the command starts, or its Python packages, changed', 'chương trình mà lệnh kiểm chạy, hoặc các gói Python của nó, đã đổi từ lần đạt'),
               ('a declared input outside the repository changed', 'một đầu vào khai báo nằm ngoài kho đã đổi'))


def _at(text):
    if not text: return None
    try: value = dt.datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    except ValueError: return None
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def _iso(value):
    return value.astimezone(dt.timezone.utc).isoformat() if value else None


def stale_words(reason):
    text = str(reason)
    return tracking_text.t(next((words for key, words in STALE_WORDS if text.startswith(key)), text))


def _names(ids):
    ids = [str(i) for i in ids if i]
    return ', '.join(ids[:4]) + (tracking_text.t(' và {n} mốc khác').format(n=len(ids) - 4) if len(ids) > 4 else '')


def owner_try(views):
    """UI58 MC (regression of 19/11): the milestone the OWNER must try now, as `plan report` reads it (report._needs / _standing: the first milestone
    not passed is pending with an owner-manual verifier -> 'nghiệm thu', 'chủ sở hữu'). Every milestone before it passed and still counts (no
    recheck, no stale pass, no pass that could not be compared). Milestone roots only: an engine root names its next step itself. -> view or None."""
    for v in views or []:
        clean = not (v.get('stale') or v.get('needs_recheck') or v.get('current_unknown'))
        if v.get('state') == 'passed' and clean: continue
        return v if v.get('state') == 'pending' and v.get('verifier') == 'owner-manual' and clean else None
    return None


def owner_try_step(view):
    """The owner's step for `owner_try(...)`, one sentence (the same words on the list row, the task page and the "Cần bạn" item)."""
    title = ' '.join(str(view.get('title') or '').split())[:120]
    return tracking_text.t('Bạn thử và ghi kết quả mốc {id}').format(id=view['id']) + (': ' + title if title else '')


def _who(pin):
    """The executor a plan assigns to a node (engine definition), worded as an assignment: it does not prove who ran."""
    if not isinstance(pin, dict): return None
    words = [str(pin[k]) for k in ('provider', 'model') if pin.get(k)]
    return (tracking_text.t('Được giao theo kế hoạch: ') + ' · '.join(words)) if words else None


def _milestone_state(view, checking):
    if view['id'] in checking: return 'checking'
    if view.get('current_unknown'): return 'unknown'
    if view.get('needs_recheck') or (view.get('stale') and view['state'] != 'failed'): return 'recheck'
    if view['state'] == 'failed' and (view.get('last_verdict') or {}).get('result') == 'inconclusive': return 'inconclusive'   # #58: a timeout is not a failure
    return view['state'] if view['state'] in MILESTONE_STATES else 'pending'


def _repairs(view):
    """#58: the repair rounds of a milestone as the contract counts them (verdict.stop_reason): a failed or inconclusive verdict uses one; after
    max_repairs of them the next one that does not pass stops the plan."""
    used, cap = view.get('failures'), view.get('max_repairs')
    if not isinstance(used, int) or not isinstance(cap, int): return None
    left = max(0, cap - used)
    return {'used': used, 'max': cap, 'left': left,
            'text': tracking_text.t('đã dùng {used}/{cap} lượt sửa').format(used=used, cap=cap)
                    + (tracking_text.t(', còn {left}').format(left=left) if left else tracking_text.t(', đây là lần thử cuối'))}


def stop_words(reason):
    text = str(reason or '')
    words = next((words for key, words in STOP_WORDS if text.startswith(key)), None)
    return tracking_text.t(words) if words else text[:120] or tracking_text.t('không rõ lý do dừng')


def _fixed(note):
    """A fixed note of another module (plan, policy_epoch, tracking) in this view's language; anything not in the table stays as written."""
    return tracking_text.t(note) if note else note


def milestone_checks(views, history, revision, now, lost):
    """Every milestone of the contract revision `revision` with its checks, from verdict.* events of the root (sourced times only).

    `lost(run)` names why an open run is lost (verdict.lost_reason) or None while it lives. A check is one verdict run (start, end, result) or
    a verdict recorded without a run; its `seconds` is the run's own span, None when either end has no time."""
    runs, by_run, loose = {}, {}, []
    for seq, kind, p, at in history:
        if kind not in RUN_KINDS or p.get('revision') != revision: continue
        mid, rid = p.get('milestone'), p.get('run_id')
        if kind == 'verdict.run_started':
            check = {'run_id': rid, 'milestone': mid, 'seq': seq, 'started': _iso(_at(p.get('started')) or _at(at)), 'ended': None, 'receipt': None,
                     'result': None, 'state': 'open', 'kind': p.get('kind'), 'deadline': p.get('deadline'), 'pid': p.get('pid'), 'host': p.get('host')}
            runs.setdefault(mid, []).append(check); by_run[rid] = check
        elif kind == 'verdict.receipt_issued':
            check = by_run.get(rid) or next((c for c in reversed(runs.get(mid, [])) if c['state'] == 'open' and c['receipt'] is None), None)
            if check is not None: check.update(ended=_iso(_at(at)), receipt=p.get('receipt'), state='receipt')
        elif kind == 'verdict.run_abandoned':
            check = by_run.get(rid)
            if check is not None and check['state'] == 'open': check.update(ended=_iso(_at(at)), state='abandoned', reason=str(p.get('reason') or '')[:120])
        elif kind == 'verdict.recorded':
            check = next((c for c in reversed(runs.get(mid, [])) if c['receipt'] and c['receipt'] == p.get('receipt') and c['result'] is None), None)
            if check is not None:
                check.update(result=p.get('result'), artifact=p.get('artifact_sha'), recorded=_iso(_at(at)), by=p.get('by'), state='done')
            else:
                loose.append({'milestone': mid, 'seq': seq, 'run_id': None, 'started': None, 'ended': None, 'recorded': _iso(_at(at)),
                              'result': p.get('result'), 'artifact': p.get('artifact_sha'), 'by': p.get('by'), 'state': 'done', 'receipt': p.get('receipt')})
    for check in loose: runs.setdefault(check['milestone'], []).append(check)
    rows, checking = [], set()
    for mid, items in runs.items():
        for c in items:
            if c['state'] == 'open':
                why = lost(c)
                if why: c.update(state='lost', lost=why)
                else: checking.add(mid)
            a, b = _at(c.get('started')), _at(c.get('ended'))
            c['seconds'] = (b - a).total_seconds() if a and b and b >= a else None
        items.sort(key=lambda c: c['seq'])
    for v in views:
        mine = runs.get(v['id'], [])
        state = _milestone_state(v, checking)
        last = next((c for c in reversed(mine) if c.get('result')), None)
        timed = [c['seconds'] for c in mine if isinstance(c.get('seconds'), (int, float))]
        rows.append({'id': v['id'], 'title': v.get('title'), 'state': state, 'label': tracking_text.t(MILESTONE_STATES[state]),
                     'reason': tracking_text.receipt(v.get('last_reason')) if state in ('failed', 'inconclusive') else None, 'repairs': _repairs(v),
                     'checks': [{k: c.get(k) for k in ('run_id', 'seq', 'started', 'ended', 'recorded', 'result', 'artifact', 'state', 'seconds', 'by', 'lost', 'reason')}
                                for c in mine],
                     'failures': len([c for c in mine if c.get('result') and c['result'] != 'pass']),
                     'last_result': last.get('result') if last else None, 'last_at': (last.get('recorded') or last.get('ended')) if last else None,
                     'check_seconds': sum(timed) if timed else None, 'untimed_checks': len(mine) - len(timed),
                     'note': _fixed(v.get('recheck_note')) or (tracking_text.t(CURRENT_UNKNOWN) if v.get('current_unknown') else None) or _fixed(v.get('reuse_note'))
                             or ((tracking_text.t('bằng chứng không còn khớp bản hiện tại') + (': ' + '; '.join(dict.fromkeys(stale_words(r) for r in v['stale_reasons'])) if v.get('stale_reasons') else '')
                                  + ('' if v.get('stale_reasons') else tracking_text.t(' (mã đã đổi sau lần kiểm)')))[:200] + ('. ' + _fixed(v['order_note']) if v.get('order_note') else '') if v.get('stale') else _fixed(v.get('evidence_reason')))})
    return {'revision': revision, 'rows': rows, 'timed': any(c.get('started') and c.get('ended') for r in rows for c in r['checks']),
            'basis': tracking_text.t('verdict.run_started → verdict.receipt_issued (thời gian chạy bộ kiểm) và verdict.recorded (kết quả); '
                                     'không phải thời gian làm việc; khoảng trống giữa hai lần kiểm không phải thời gian chờ')}


def _engine(state, engine_view, active, needs, acceptance, level, progress=None):
    nodes = engine_view.get('nodes') or {}
    defs = {n.get('id'): n for n in ((engine_view.get('definition') or {}).get('nodes') or [])}
    def title(nid): return f"{nid} — {defs[nid]['goal']}"[:120] if defs.get(nid, {}).get('goal') else nid
    held = [nid for nid, r in nodes.items() if r.get('phase') == 'held']
    failed = sorted(set((engine_view.get('failed_blockers') or {})) | {nid for nid, r in nodes.items() if r.get('verification_result') == 'fail' and r.get('state') != 'verified'})
    produced = [nid for nid, r in nodes.items() if r.get('state') == 'produced']
    pending = [nid for nid, r in nodes.items() if r.get('phase') == 'pending']
    assigned = lambda nid: _who((defs.get(nid) or {}).get('executor'))
    if held or failed:
        target = (held or failed)[0]
        why = (tracking_text.t('Phần việc {ids} bị giữ').format(ids=', '.join(held)) + (': ' + str(nodes[held[0]].get('reason'))[:120] if nodes[held[0]].get('reason') else '')) if held \
            else tracking_text.t('Phần việc {ids} kiểm không đạt').format(ids=', '.join(failed))
        if acceptance.get('open_findings'):
            why += '. ' + tracking_text.finding_blocker(acceptance['reason'])
        return 'fix', why, tracking_text.t('Sửa {target} rồi kiểm lại').format(target=title(target)), assigned(target), 'assigned' if assigned(target) else None
    if acceptance.get('open_findings') and not active:
        return 'fix', tracking_text.finding_blocker(acceptance['reason']), tracking_text.t('Sửa finding và kiểm lại đúng phạm vi'), None, None
    stalled = [nid for nid, p in (progress or {}).items() if p.get('status') == 'blocked' and nodes.get(nid, {}).get('phase') == 'running']
    if stalled:                     # the running attempt's own executor reported it is blocked: still running, not "needs a fix"
        why = (progress[stalled[0]].get('reason') or '')[:160]
        return 'doing', tracking_text.t('Phần việc {ids} đang chạy nhưng báo bị chặn').format(ids=', '.join(stalled)) + (': ' + why if why else ''), \
            tracking_text.t('Gỡ chặn cho {target}').format(target=title(stalled[0])), assigned(stalled[0]), 'assigned' if assigned(stalled[0]) else None
    if active:
        target = next((a.get('node') for a in active if a.get('node')), None)
        return 'doing', tracking_text.t('Đang có lượt chạy') + (tracking_text.t(' của phần việc {node}').format(node=target) if target else ''), \
            tracking_text.t('Chờ lượt chạy của {target} kết thúc').format(target=title(target)) if target else tracking_text.t('Chờ lượt chạy kết thúc'), \
            assigned(target) if target else None, 'assigned' if target and assigned(target) else None
    if produced:
        return 'check', tracking_text.t('Phần việc {ids} đã có đầu ra, chưa kiểm').format(ids=', '.join(produced)), \
            tracking_text.t('Kiểm đầu ra của {target}').format(target=title(produced[0])), tracking_text.t(CHECKER), 'checker'
    if level == 'verified':
        if acceptance.get('ready'):
            return 'accept', tracking_text.t('Mọi phần việc đã kiểm đạt'), tracking_text.t('Bạn nghiệm thu hoặc nêu điều chưa đạt'), tracking_text.t(OWNER), 'owner'
        return 'check', acceptance.get('reason') or tracking_text.t('Chờ kiểm đủ điều kiện bàn giao'), tracking_text.t('Hoàn tất kiểm bàn giao'), tracking_text.t(CHECKER), 'checker'
    if not nodes:
        return 'todo', tracking_text.t('Đã duyệt, chưa có kế hoạch nội bộ'), tracking_text.t('Lập kế hoạch nội bộ (engine revise)'), None, None
    started = any(r.get('attempt') or r.get('state') not in (None, 'none') for r in nodes.values())
    if pending:
        return ('doing' if started else 'todo'), tracking_text.t('Chờ bắt đầu phần việc {ids}').format(ids=', '.join(pending)) if started \
            else tracking_text.t('Đã duyệt, chưa phần việc nào bắt đầu'), \
            tracking_text.t('Bắt đầu {target}').format(target=title(pending[0])), assigned(pending[0]), 'assigned' if assigned(pending[0]) else None
    return 'unknown', tracking_text.t('Không có phần việc đang chạy, bị giữ hay chờ; sổ không đủ để kết luận'), None, None, None


def _then_owner(views, blockers):
    """UIMOCK rev 9: ' trước khi bạn thử mốc X' when an owner-manual milestone not yet passed waits behind `blockers` (milestones that are not
    passed, or whose pass is not counted): the page names what blocks the owner's step instead of asking for it."""
    ids = [v['id'] for v in views]
    first = min((ids.index(b) for b in blockers if b in ids), default=None)
    mine = next((v for v in views[first + 1:] if v.get('verifier') == 'owner-manual' and v.get('state') != 'passed'), None) if first is not None else None
    return tracking_text.t(' trước khi bạn thử mốc {id}').format(id=mine['id']) if mine else ''


def _plain(views, rows, acceptance, level, has_started):
    """(stage, reason, next, by_text, by, label or None). #58: a real failure, a check that did not conclude (timeout), a pass the project has left
    and a pass that could not be compared with the project now are four different things, each with its reason and its own next step."""
    by_id = {r['id']: r for r in rows}
    def having(st): return [v['id'] for v in views if by_id.get(v['id'], {}).get('state') == st]
    failed, checking, recheck, unclear, unknown, left = (having(s) for s in ('failed', 'checking', 'recheck', 'inconclusive', 'unknown', 'pending'))
    def why(mid): return by_id[mid].get('reason')
    if checking:
        return 'check', tracking_text.t('Đang kiểm mốc {names}').format(names=_names(checking)), \
            tracking_text.t('Chờ kết quả kiểm {names}').format(names=_names(checking)), tracking_text.t(CHECKER), 'checker', None
    if failed:
        return 'fix', tracking_text.t('Mốc {names} kiểm không đạt').format(names=_names(failed)) + (': ' + why(failed[0]) if why(failed[0]) else ''), \
            tracking_text.t('Sửa và kiểm lại mốc {names}').format(names=_names(failed)) + _then_owner(views, failed), None, None, None
    if unclear:
        return 'check', tracking_text.t('Mốc {names} chưa kết luận được').format(names=_names(unclear)) + (': ' + why(unclear[0]) if why(unclear[0]) else '') \
            + tracking_text.t('; đây không phải kiểm không đạt'), \
            tracking_text.t('Kiểm môi trường chạy (máy bận, mạng, thời hạn của bộ kiểm) rồi chạy lại bộ kiểm mốc {names}').format(names=_names(unclear)) \
            + _then_owner(views, unclear), None, None, tracking_text.t(LABELS['inconclusive'])
    if recheck:
        notes = [by_id[m].get('note') for m in recheck if by_id[m].get('note')]
        return 'check', tracking_text.t('Mốc {names} từng đạt trên bản trước, cần kiểm lại trên bản đang xem: lần đạt trước không còn được tính').format(names=_names(recheck)) \
            + (tracking_text.t(' vì {note}').format(note=notes[0]) if notes else ''), \
            tracking_text.t('Kiểm lại mốc {names}').format(names=_names(recheck)) + _then_owner(views, recheck), None, None, tracking_text.t(LABELS['recheck'])
    if unknown:
        return 'unknown', tracking_text.t('Mốc {names}: ').format(names=_names(unknown)) + tracking_text.t(CURRENT_UNKNOWN), \
            tracking_text.t('Mở lại khi đọc được thư mục dự án, hoặc kiểm lại mốc {names}').format(names=_names(unknown)) + _then_owner(views, unknown), \
            None, None, tracking_text.t(LABELS['unknown'])
    mine = owner_try(views)
    if mine is not None:          # UI58 MC: an owner-manual milestone is the owner's to try and record, never AI work ("chưa rõ ai làm")
        before = [v['id'] for v in views[:views.index(mine)]]
        head = tracking_text.t('Các mốc {names} đã đạt; mốc ').format(names=_names(before)) if before else tracking_text.t('Mốc ')
        return 'accept', head + str(mine['id']) + tracking_text.t(' do bạn tự thử và ghi kết quả (bộ kiểm OneCrew không kiểm mốc này), rồi bạn nghiệm thu'), \
            owner_try_step(mine), tracking_text.t(OWNER), 'owner', tracking_text.t(LABELS['owner_try'])
    plain = _plain_rest(views, left, acceptance, level, has_started)
    return plain + (None,)


def _plain_rest(views, left, acceptance, level, has_started):
    if level == 'verified' or not left:
        if acceptance.get('ready'):
            return 'accept', tracking_text.t('Mọi mốc đã kiểm đạt'), tracking_text.t('Bạn nghiệm thu hoặc nêu điều chưa đạt'), tracking_text.t(OWNER), 'owner'
        return 'check', acceptance.get('reason') or tracking_text.t('Mọi mốc có kết quả đạt, chưa đủ điều kiện nghiệm thu'), tracking_text.t('Hoàn tất kiểm bàn giao'), None, None
    then = _then_owner(views, left[:1])
    step = tracking_text.t('Làm và kiểm mốc {id}').format(id=left[0])
    if not has_started:
        return 'todo', tracking_text.t('Đã duyệt, chưa có lần kiểm nào'), step + then, None, None
    return 'doing', tracking_text.t('Chưa kiểm mốc {names}').format(names=_names(left)), step + then, None, None


def situation(*, state, views, checks, engine_view, attempts, active, requests, needs, acceptance, level, has_started, guidance, status_kind, status_reason,
              progress=None):
    """The `situation` of one root (see the module docstring). `checks` is milestone_checks(...) for a root without an engine, else None."""
    acceptance = acceptance or {}
    rows = (checks or {}).get('rows') or []
    unknown_attempts = [a for a in attempts if a.get('status') == 'unknown']
    lost_checks = [(r['id'], c) for r in rows for c in r['checks'] if c.get('state') == 'lost']
    live_checks = [r['id'] for r in rows if r['state'] == 'checking']
    by, by_text, next_text, src, label = None, None, None, ['tracking.situation'], None
    if state['status'] == 'accepted':
        stage, reason = 'done', tracking_text.t('Bạn đã nghiệm thu')
    elif state['status'] == 'closed':
        stage, reason = 'closed', tracking_text.t('Plan đã đóng; đóng không phải nghiệm thu')
    elif state['status'] == 'stopped_with_report' or ((guidance or {}).get('state') == 'stopped' and not active):
        stage = 'stopped'
        stop = state['stopped'].get(state['latest']) or {}
        reason = (tracking_text.t('Dừng có báo cáo ở mốc {id}').format(id=stop.get('milestone') or '?') + (': ' + stop_words(stop['reason']) if stop.get('reason') else '')) \
            if state['status'] == 'stopped_with_report' else tracking_text.t(str((guidance or {}).get('reason') or 'OneCrew đã dừng việc này'))[:200]
        next_text = tracking_text.t('Đọc báo cáo dừng và quyết định đi tiếp hay kết thúc')
    elif state['status'] == 'proposed' and not has_started:
        stage, reason = 'todo', tracking_text.t('Kế hoạch bản {revision} chưa được duyệt').format(revision=state['latest'])
    elif unknown_attempts:
        stage, reason = 'unknown', tracking_text.t('Lượt chạy {ids} mất tín hiệu: kết quả chưa xác định').format(
            ids=', '.join(str(a.get('id'))[:16] for a in unknown_attempts[:2]))
        next_text = tracking_text.t('Đối chiếu lượt chạy trước khi làm tiếp (engine reconcile)')
    elif lost_checks and not live_checks:
        mid, c = lost_checks[-1]
        stage, reason = 'unknown', tracking_text.t('Lần kiểm mốc {id} mất tín hiệu ({why}): kết quả chưa xác định').format(
            id=mid, why=tracking_text.t('tiến trình không còn') if c.get('lost') == 'process_gone' else tracking_text.t('quá hạn chạy'))
        next_text = tracking_text.t('Kiểm lại mốc {names}').format(names=mid)
    elif engine_view is None and acceptance.get('open_findings') and not active and not any(r['state'] in ('failed', 'inconclusive', 'checking') for r in rows):
        stage, reason, next_text = 'fix', tracking_text.finding_blocker(acceptance['reason']), tracking_text.t('Sửa finding và kiểm lại đúng phạm vi')
    elif engine_view is not None:
        stage, reason, next_text, by_text, by = _engine(state, engine_view, active, needs, acceptance, level, progress)
        g = guidance or {}
        if g.get('owner_only') and not active:       # the engine's own next step says only the owner can take it (e.g. amend_grant: handoff blocked)
            if g.get('state') in ('stopped', 'handoff_blocked'): stage = 'stopped'
            owner_reason = tracking_text.t(str(g.get('reason') or ''))[:200]
            if owner_reason and owner_reason != reason:
                reason = reason + '. ' + owner_reason if acceptance.get('open_findings') else owner_reason
            next_text = tracking_text.t(OWNER_STEPS.get(g.get('kind'), 'Quyết định của bạn theo bước tiếp theo của OneCrew'))
            by, by_text = 'owner', tracking_text.t(OWNER)
            src.append('engine.next_action:' + str(g.get('kind')))
    elif views:
        stage, reason, next_text, by_text, by, label = _plain(views, rows, acceptance, level, has_started)
    else:
        stage, reason = 'unknown', status_reason or tracking_text.t('Hợp đồng không đọc được; không suy được trạng thái')
    owner_needs = [n for n in (needs or []) if n.get('kind') in ('approve', 'request', 'accept', 'stopped', 'owner_try')]
    if owner_needs:
        n = owner_needs[0]
        by, by_text = 'owner', tracking_text.t(OWNER)
        if n['kind'] == 'request' and state['status'] == 'stopped_with_report' and not n.get('owner_ask'):
            next_text = tracking_text.t(OWNER_STEPS['owner_decision'])          # #58: the stop question the verifier writes is in English; the decision in the owner's words
        else:
            next_text = n.get('owner_ask') or tracking_text.t({'approve': 'Duyệt hoặc yêu cầu sửa kế hoạch', 'accept': 'Nghiệm thu hoặc nêu điều chưa đạt',
                                                               'stopped': 'Quyết định sau khi dừng', 'request': 'Trả lời câu hỏi',
                                                               'owner_try': 'Bạn thử và ghi kết quả mốc chờ bạn'}[n['kind']]) \
                + (': ' + str(n.get('question'))[:140] if n['kind'] == 'request' and n.get('question') else '')
        src.append('needs_user:' + n['kind'])
    if stage in ('done', 'closed'): next_text, by, by_text = None, None, None
    if not by_text and next_text: by_text = tracking_text.t(NO_HANDLER)
    running = [a for a in active if a.get('status') in ('reserved', 'running')]
    if running:
        names = [tracking_text.t('phần việc {node}').format(node=a['node']) if a.get('node') else tracking_text.t('lượt {attempt}').format(attempt=str(a.get('attempt'))[:12])
                 for a in running]
        # the latest sourced signal of a running attempt: its start or its executor's last progress observation; how old it is, not a verdict on it
        signals = [a.get('since') for a in running] + [((progress or {}).get(a.get('node')) or {}).get('observed_at') or ((progress or {}).get(a.get('node')) or {}).get('received_at')
                                                        for a in running if a.get('node')]
        stamps = [t for t in (_at(x) for x in signals if x) if t]
        activity = {'running': True, 'text': tracking_text.t('Sổ ghi lượt chạy đang mở: ') + ', '.join(names), 'since': min((a.get('since') for a in running if a.get('since')), default=None),
                    'last_signal': _iso(max(stamps)) if stamps else None}
    elif live_checks:
        starts = [c.get('started') for r in rows if r['id'] in live_checks for c in r['checks'] if c.get('state') == 'open']
        activity = {'running': True, 'text': tracking_text.t('Đang chạy bộ kiểm mốc {names}').format(names=_names(live_checks)), 'since': min([s for s in starts if s], default=None)}
    else:
        activity = {'running': False, 'text': tracking_text.t(NOTHING_RUNS), 'since': None}
    activity.setdefault('last_signal', None)
    # #58: a pass that needs a recheck, or that could not be compared with the project now, is not counted
    passed = len([v for v in views if v.get('state') == 'passed' and not v.get('stale') and not v.get('current_unknown')]) if views and engine_view is None else None
    milestones = {'passed': passed, 'total': len(views), 'text': tracking_text.t('Đạt {passed}/{total} mốc').format(passed=passed, total=len(views)),
                  'note': tracking_text.t('số mốc đạt, không phải phần trăm công việc')} if passed is not None else None
    # #58: the repair rounds of the milestone in trouble, and a warning when the next check is its last try. A warning is not a decision: the
    # owner decides only once the plan stops (milestone.stopped -> a request), which `needs` carries.
    focus = next((r for r in rows if r['state'] in ('failed', 'inconclusive')), None) if stage not in ('done', 'closed', 'stopped') else None
    repairs = dict(focus['repairs'], milestone=focus['id']) if focus and focus.get('repairs') else None
    warning = tracking_text.t('Mốc {id} đã dùng hết {max} lượt sửa: nếu lần kiểm tới vẫn không đạt, việc sẽ dừng và chờ bạn quyết định. '
                              'Đây là cảnh báo, bạn chưa cần làm gì.').format(id=focus['id'], max=repairs['max']) \
        if repairs and repairs['left'] == 0 and not owner_needs else None
    return {'stage': stage, 'label': label or tracking_text.t(STAGES[stage]),'reason': reason, 'next': next_text, 'next_by': by,
            'next_by_text': by_text if next_text else None, 'activity': activity, 'milestones': milestones,
            'repairs': repairs, 'warning': warning,
            'no_owner_decision': not owner_needs and by != 'owner', 'source': src}


RECHECK_TEXT = ('Mốc {ids} từng đạt trên bản trước; bản đang xem đã khác (mã, quy tắc kiểm hoặc chương trình kiểm đã đổi sau lần đạt), nên cần kiểm lại trên bản này. '
                'Lần đạt cũ không còn được tính')


def _clock(iso):
    at = _at(iso)
    return at.astimezone(dt.timezone.utc).strftime('%H:%M %d/%m UTC') if at else str(iso or '')


def validity(state, views, rows, engine_view, current, as_of=None, reused=False):
    """#58: can the owner still trust the result the task page shows? `current` says how the views were read: 'compared' (judged against the project
    as it is now, as `plan report` reads them), 'unknown' (the project's current artifact could not be read) or None (the list: the ledger's own
    record, nothing hashed). UI58 MC (D4): the list reuses the task page's last comparison (`reused`, made at `as_of`) and says when it was made;
    without one it says the result was not compared. Returns {kind, label, text, as_of, compared}; engine roots are not judged here (None)."""
    if engine_view is not None or not views: return None
    by_id = {r['id']: r for r in rows or []}
    def having(st): return [v['id'] for v in views if (by_id.get(v['id']) or {}).get('state', v.get('state')) == st]
    when = tracking_text.t(' (theo lần so của trang việc lúc {clock}; mã đổi sau lúc đó chỉ thấy khi mở lại việc)').format(clock=_clock(as_of)) if reused and as_of else ''
    def out(kind, text, compared=None):
        return {'kind': kind, 'label': tracking_text.t(VALIDITY[kind]), 'text': text + (when if compared else ''), 'as_of': as_of if compared else None,
                'compared': bool(compared)}
    if state.get('status') == 'accepted': return out('accepted', tracking_text.t('Bạn đã nghiệm thu bản đã giao; kết quả đọc theo lần nghiệm thu'))
    if having('stopped'):
        return out('failed', tracking_text.t('Mốc {names} đã dừng vì không đạt sau khi dùng hết giới hạn sửa của kế hoạch').format(names=_names(having('stopped'))))
    if having('failed'): return out('failed', tracking_text.t('Mốc {names} kiểm không đạt trên lần kiểm mới nhất').format(names=_names(having('failed'))))
    if having('inconclusive'):
        return out('inconclusive', tracking_text.t('Lần kiểm mới nhất của mốc {names} không ra kết luận (ví dụ hết giờ)').format(names=_names(having('inconclusive'))))
    if having('recheck'): return out('recheck', tracking_text.t(RECHECK_TEXT).format(ids=_names(having('recheck'))), current in ('compared', 'unknown'))
    if having('unknown') or current == 'unknown': return out('unknown', tracking_text.t(CURRENT_UNKNOWN), True)
    passed = having('passed')
    if not passed: return out('none', tracking_text.t('Chưa mốc nào có lần kiểm đạt'))
    if current == 'compared': return out('valid', tracking_text.t('Các mốc đã đạt ({names}) còn khớp với bản hiện tại của dự án').format(names=_names(passed)), True)
    if current == 'copy': return out('not_compared', tracking_text.t('Đạt theo lần kiểm ghi trong bản sao sổ. Đã tắt so với bản hiện tại.'))
    return out('not_compared', tracking_text.t('Danh sách chưa so việc này với bản hiện tại của dự án (danh sách không băm từng dự án); mở việc để so'))
