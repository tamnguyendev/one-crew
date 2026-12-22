"""MOHINH45B (D3): the ladder a lead climbs when a helper's answer fails, a pure function of the attempts so far. The lead never writes the work itself.

next_step(attempts, files, candidates) -> {'step', ..., 'why'}. Steps: done; smaller (half the limit, not under 40); split-files (more than one file) or
split-lines; switch (the SAME role on another model it declares in `fallback_models`; never another role); report (to the coordinator, who adds a role by
amending the contract or asks the owner). A quota ends the role at once (switch when a fallback model is left, else report); an error or a patch outside the scope is reported at once; MAX_CALLS calls on a task are reported.
"""
from .model_profile import START

MAX_CALLS = 6
STEPS = ('done', 'smaller', 'split-files', 'split-lines', 'switch', 'report')
LOWEST = 40


TAIL = ' Không giao sang vai khác; cần thêm vai thì sửa hợp đồng hoặc hỏi chủ.'


def candidates(block, role_name):
    """[{'role', 'model'}] the fallback models of `role_name` itself: every model in its `fallback_models` (a list of strings, empty when missing or malformed)
    other than its main model. Never another role: the role stays the same, only the model changes; none declared means the ladder ends in a report."""
    me = next((r for r in block.get('roles') or [] if r.get('name') == role_name), None)
    if me is None: return []
    declared = me.get('fallback_models')
    if not isinstance(declared, list): return []
    out = []
    for model in declared:
        if isinstance(model, str) and model and model != me.get('model') and all(c['model'] != model for c in out): out.append({'role': role_name, 'model': model})
    return out


def next_step(attempts, files, candidates):
    last = attempts[-1]
    candidates = [c for c in candidates if c.get('role') == last.get('role')]       # second line of defence: the ladder never hands the work to another role
    # a call that passed ends the task even at the sixth call: the six-call cap stops further calls after failures, it never turns a passing answer into a report
    # (pinned order of the checker interface: last code None -> done, then len >= MAX_CALLS -> report).
    if last['code'] is None: return {'step': 'done', 'why': 'Lần này đạt: việc xong.'}
    report = {'step': 'report', 'why': 'Báo điều phối: thang giao việc dừng ở đây, lead không viết thay.' + TAIL}
    if len(attempts) >= MAX_CALLS: return dict(report, why=f'Đã gọi {len(attempts)} lần: báo điều phối.' + TAIL)
    if last['code'] in ('error', 'out_of_scope'): return dict(report, why=f'Lỗi {last["code"]}: báo điều phối ngay.' + TAIL)
    used = {a['model'] for a in attempts}
    other = next((c for c in candidates if c['model'] not in used), None)
    switch = {'step': 'switch', 'role': last.get('role'), 'model': other['model'], 'why': 'Giữ vai, đổi sang mô hình chưa thử.'} if other else None
    if last['code'] == 'quota': return switch or dict(report, why='Hết hạn mức và không còn mô hình khác: báo điều phối.' + TAIL)
    failed = 0
    for attempt in reversed(attempts):
        if attempt['code'] is None: break
        failed += 1
    if failed == 1: return {'step': 'smaller', 'limit': max(LOWEST, (last['limit'] or START) // 2), 'why': 'Trượt một lần: xin giới hạn dòng nhỏ hơn.'}
    if failed == 2:
        if len(files) > 1: return {'step': 'split-files', 'why': 'Trượt hai lần liền: chia việc theo tệp.'}
        return {'step': 'split-lines', 'why': 'Trượt hai lần liền: chia việc theo đoạn dòng.'}
    if failed == 3: return switch or dict(report, why='Trượt ba lần liền và không còn mô hình khác: báo điều phối.' + TAIL)
    return dict(report, why='Trượt bốn lần liền: báo điều phối.' + TAIL)
