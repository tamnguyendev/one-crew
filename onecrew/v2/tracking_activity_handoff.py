"""Owner-facing summary derived from the events in one read-only activity response."""
from . import tracking, tracking_text


def owner_action(conn, task_id, checkpoint):
    """Only a real unanswered request or an acceptance request calls for the owner."""
    row = conn.execute("""SELECT json_extract(payload,'$.question') AS question,
                                 count(*) OVER () AS total
                            FROM requests WHERE task_id=? AND state='pending'
                           ORDER BY created_at,id LIMIT 1""", (task_id,)).fetchone()
    actions = []
    if row:
        if row['total'] == 1 and isinstance(row['question'], str) and row['question'].strip():
            actions.append(tracking_text.t('Cần bạn trả lời: ') + tracking.clean(row['question'], 240))
        else:
            actions.append(tracking_text.t('Cần bạn trả lời {total} yêu cầu').format(total=row['total']))
    if checkpoint.get('acceptance') == 'pending':
        actions.append(tracking_text.t('Đang chờ bạn nghiệm thu'))
    return ' · '.join(actions) or tracking_text.t('Chưa có việc cần bạn xử lý')


def _link_dispatch(items, worker):
    notes = {}
    confirmed = set()
    for item in items:
        key = item.pop('_note_sha256', None)
        if key:
            notes.setdefault(key, []).append(item)
        dispatch = item.pop('dispatch_note_sha256', None)
        if dispatch:
            confirmed.add(dispatch)
    for key in confirmed.intersection(notes):
        if worker and len(notes[key]) == 1:
            notes[key][0]['assignee'] = worker


def _link_reviews(items):
    edits = [i for i in items if i['kind'] == 'edit']
    latest = {e.get('path'): e for e in edits}
    active = {}
    for review in (i for i in items if i['kind'] == 'review'):
        candidate = review.get('candidate')
        requested = tracking._at(review.get('requested_at'))
        matches = [e for e in edits if candidate and e.get('candidate') == candidate
                   and (not review.get('path') or review['path'] == e.get('path'))]
        target = None
        if requested and len({e.get('path') for e in matches}) == 1:
            # A newly recorded edit, even a revert to identical bytes, cannot inherit an earlier review.
            target = next((e for e in reversed(matches) if tracking._at(e.get('at'))
                           and tracking._at(e['at']) <= requested), None)
        review['matches_edit'] = target is not None
        review['current_edit'] = target is not None and target is latest.get(target.get('path'))
        review['current'] = review['current_edit'] and not review.get('stale')
        if target:
            review['edit_id'] = target['id']
        # A second consultation by the same reviewer supersedes the first for its pinned result.
        if review['current']:
            key = (target.get('path'), review['actor'])
            previous = active.get(key)
            if previous is None or requested >= tracking._at(previous['requested_at']):
                if previous:
                    previous['current'] = False
                active[key] = review
            else:
                review['current'] = False
    return latest, list(active.values())


_EXECUTION = {
    'queued': 'Đã nhận công việc', 'created': 'Đã nhận công việc',
    'running': 'Worker đang thực hiện', 'paused': 'Worker đang tạm dừng',
    'waiting': 'Worker đang chờ', 'completed': 'Worker đã hoàn tất',
    'cancelling': 'Đang dừng công việc', 'cancelled': 'Công việc đã hủy',
    'failed': 'Lượt chạy gặp lỗi', 'blocked': 'Công việc đang bị chặn',
}


def _result(status, checkpoint, latest, reviews):
    word = tracking_text.t
    if checkpoint.get('acceptance') == 'accepted':
        return word('Đã nghiệm thu'), 'positive'
    if status in ('failed', 'blocked', 'cancelled', 'cancelling'):
        return word(_EXECUTION[status]), 'attention'
    if checkpoint.get('verification') == 'failed':
        return word('Kiểm chứng chính thức chưa đạt'), 'attention'
    # An unresolved or failed review must not be hidden behind another reviewer's PASS.
    for review in reviews:
        if review.get('verdict_code') == 'FAIL':
            return review['actor'].capitalize() + word(' đánh giá bản sửa chưa đạt'), 'attention'
    for review in reviews:
        name = review['actor'].capitalize()
        if review['status'] == 'running':
            return name + word(' đang review bản sửa'), 'neutral'
        if review['status'] in ('queued', 'waiting_input'):
            return word('Đang chờ {name} review bản sửa').format(name=name), 'neutral'
        if review.get('verdict_code') == 'INCONCLUSIVE':
            return name + word(' chưa thể kết luận về bản sửa'), 'neutral'
        if review.get('verdict_code') != 'PASS':
            return word('Bản sửa chưa có kết luận review đạt'), 'neutral'
    if reviews and {r['edit_id'] for r in reviews} == {edit['id'] for edit in latest.values()}:
        names = ', '.join(dict.fromkeys(r['actor'].capitalize() for r in reviews))
        return names + word(' đã review đạt'), 'positive'
    if latest:
        if any(not edit.get('candidate') for edit in latest.values()):
            return word('Đã ghi lần sửa mới, chưa xác định được phiên bản'), 'neutral'
        return word('Bản sửa mới chưa có kết quả review'), 'neutral'
    return word(_EXECUTION.get(status, 'Chưa có kết quả bàn giao')), 'neutral'


def summarize(items, title, status, checkpoint, action, scope_path=None):
    worker = next((i.get('worker') for i in items if i['id'].startswith('assignment:')), None)
    _link_dispatch(items, worker)
    latest, reviews = _link_reviews(items)
    headline, tone = _result(status, checkpoint, latest, reviews)
    # Imported jobs often use a whole contract as their title. Prefer the one declared file to a cut-off prompt.
    if scope_path and len(title or '') > 90:
        title = tracking_text.t('Chỉnh sửa ') + scope_path
    return {'title': tracking.row_title(title, title, limit=86) or tracking_text.t('Công việc', 'handoff'),
            'headline': headline, 'action': action, 'tone': tone}
