"""MOHINH45B (D3): the ladder a lead climbs when a helper's answer fails, a pure function of the attempts so far. The lead never writes the work itself.

next_step(attempts, files, candidates) -> {'step', ..., 'why'}. Steps: done; smaller (half the limit, not under 40); split-files (more than one file) or
split-lines; switch (another model of the same mode, and of the same tier when the block has tiers); report (to the coordinator). A quota ends the
role at once (switch); an error or a patch outside the scope is reported at once; MAX_CALLS calls on a task are reported.
"""
from .model_profile import START

MAX_CALLS = 6
STEPS = ('done', 'smaller', 'split-files', 'split-lines', 'switch', 'report')
LOWEST = 40


def _mode(role):
    tools = role.get('tools')
    return 'write' if tools is None or {'Edit', 'Write'} & set(tools) else 'read'


def candidates(block, role_name):
    """[{'role', 'model'}] the roles that may take the work over from `role_name`: same mode, another model, and the same tier when it has one."""
    roles = block['roles']
    me = next((r for r in roles if r['name'] == role_name), None)
    if me is None: return []
    pool = [r for r in roles if r['name'] != role_name and _mode(r) == _mode(me) and r.get('model') != me.get('model')]
    mine = [t for t in block.get('tiers') or [] if role_name in t['roles']]
    if mine:
        names = {n for t in mine for n in t['roles']}
        pool = [r for r in pool if r['name'] in names]
    return [{'role': r['name'], 'model': r.get('model')} for r in pool]


def next_step(attempts, files, candidates):
    last = attempts[-1]
    # a call that passed ends the task even at the sixth call: the six-call cap stops further calls after failures, it never turns a passing answer into a report
    # (pinned order of the checker interface: last code None -> done, then len >= MAX_CALLS -> report).
    if last['code'] is None: return {'step': 'done', 'why': 'Lần này đạt: việc xong.'}
    report = {'step': 'report', 'why': 'Báo điều phối: thang giao việc dừng ở đây, lead không viết thay.'}
    if len(attempts) >= MAX_CALLS: return dict(report, why=f'Đã gọi {len(attempts)} lần: báo điều phối.')
    if last['code'] in ('error', 'out_of_scope'): return dict(report, why=f'Lỗi {last["code"]}: báo điều phối ngay.')
    used = {a['model'] for a in attempts}
    other = next((c for c in candidates if c['model'] not in used), None)
    switch = {'step': 'switch', 'role': other['role'], 'model': other['model'], 'why': 'Đổi sang vai cùng bậc, mô hình chưa thử.'} if other else None
    if last['code'] == 'quota': return switch or dict(report, why='Hết hạn mức và không còn mô hình khác: báo điều phối.')
    failed = 0
    for attempt in reversed(attempts):
        if attempt['code'] is None: break
        failed += 1
    if failed == 1: return {'step': 'smaller', 'limit': max(LOWEST, (last['limit'] or START) // 2), 'why': 'Trượt một lần: xin giới hạn dòng nhỏ hơn.'}
    if failed == 2:
        if len(files) > 1: return {'step': 'split-files', 'why': 'Trượt hai lần liền: chia việc theo tệp.'}
        return {'step': 'split-lines', 'why': 'Trượt hai lần liền: chia việc theo đoạn dòng.'}
    if failed == 3: return switch or dict(report, why='Trượt ba lần liền và không còn mô hình khác: báo điều phối.')
    return dict(report, why='Trượt bốn lần liền: báo điều phối.')
