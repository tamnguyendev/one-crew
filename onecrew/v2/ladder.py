"""MOHINH45B (D3): the ladder a lead climbs when a helper's answer fails, a pure function of the attempts so far. The lead never writes the work itself.

next_step(attempts, files, candidates) -> {'step', ..., 'why'}. Steps: done; smaller (half the limit, not under 40); split-files (more than one file) or
split-lines; switch (the SAME role on another model it declares in `fallback_models`; never another role); add-role (no model left: the lead adds a role of the same mode
by amending the contract; the gate may record it when a model of another vendor agrees) then ask-owner (the role added since the owner's approval ran dry too, or
MAX_ADDED roles were added: the owner is asked); report (to the coordinator). A quota ends the role at once (switch when a fallback model is left, else add-role);
an error or a patch outside the scope is reported at once; MAX_CALLS calls on a task are reported. No step hands work to another role or to the lead.
DOIMODEL47: a block with the owner's table `equivalent_models` changes one rule. On a quota, a refused model (`model_refused`) or a third failure the step is
switch only to an untried fallback model of the same group as the role's own model that adds no maker shared with the other side (writer against reviewer;
a pair the contract already makes of one maker may move inside that maker);
else consult (the lead asks an advisor, then decides or asks the owner). After three unusable
answers it switches by itself only inside the same maker, and shows the start of the last answer. `engine-role run` holds the reason and the call cap itself. Two different models in a row out of quota or refused are reported.
"""
from . import providers
from .amend_gate import mode_of
from .model_profile import START

MAX_CALLS = 6
MAX_ADDED = 2        # roles added since the owner's approval, as many as the amendment gate records by itself (amend_gate.MAX_AUTO)
STEPS = ('done', 'smaller', 'split-files', 'split-lines', 'switch', 'consult', 'add-role', 'ask-owner', 'report')
LOWEST = 40
WAITS = {'quota': 'hết hạn mức', 'model_refused': 'bị từ chối'}       # the call never tried the work


TAIL = ' Không giao sang vai khác; cần thêm vai thì sửa hợp đồng hoặc hỏi chủ.'


def maker(model):
    """Whose model this is, only to keep writer and reviewer apart: the known vendor, else the first word of the id (grok, qwen, glm)."""
    return providers.model_vendor(model) or str(model).lower().replace('.', '-').split('-')[0]


def candidates(block, role_name, milestones=(), done=None):
    """[{'role', 'model'}] the fallback models of `role_name` itself: every model in its `fallback_models` (a list of strings, empty when missing or malformed)
    other than its main model. Never another role: the role stays the same, only the model changes; none declared means the ladder ends in a report."""
    me = next((r for r in block.get('roles') or [] if r.get('name') == role_name), None)
    if me is None: return []
    declared = me.get('fallback_models')
    if not isinstance(declared, list): return []
    out = []
    for model in declared:
        if isinstance(model, str) and model and model != me.get('model') and all(c['model'] != model for c in out): out.append({'role': role_name, 'model': model})
    table = block.get('equivalent_models')
    if not table: return out
    main, mode = me.get('model'), mode_of(me)
    same = next((g for g in table if main in g), ())
    lead = (block.get('lead') or {}).get('model')      # a role that names no model runs as the lead (none declared: a Claude session, as the amendment gate takes it)
    theirs = [r for r in block.get('roles') or [] if mode_of(r) != mode]
    unknown = bool(lead) and providers.model_vendor(lead) is None and any(not r.get('model') for r in theirs)      # whose work that is cannot be told: no change
    other = [r.get('model') or lead or 'claude' for r in theirs]
    other += (done or {}).get('read' if mode == 'write' else 'write', ())        # who really reviewed, or really wrote, in this plan
    if mode == 'write':
        other += [((m.get('verifier') or {}).get('config') or {}).get('model') for m in milestones if (m.get('verifier') or {}).get('type') == 'reviewer']
    taken = {maker(m) for m in other if m}
    theirs_now = [m for m in other if m]

    def adds(model):      # does the change ADD a maker the other side has? A level model of the role's own maker adds none, unless it is the other side's own model
        kept = model in same and maker(model) == maker(main) and not any(providers._same_model(model, m) for m in theirs_now)
        return maker(model) in taken and not kept
    return [dict(c, equivalent=c['model'] in same, collides=unknown or adds(c['model'])) for c in out]


def _by_table(attempts, candidates):
    last = attempts[-1]
    why = WAITS.get(last['code'], 'không cho câu trả lời dùng được ba lần liền')
    told = f" Model {last['model']} {why}." + (f" Máy nói: {last['said']}" if last.get('said') else '')
    bad = last['code'] not in WAITS      # three answers that could not be used: a model that declines in words looks the same, so the lead sees the words
    if bad: told += f" Đầu câu trả lời cuối: «{last['answer']}»" if last.get('answer') else ' Lần cuối không có câu trả lời nào.'

    def stop(text): return {'step': 'report', 'why': text + told + TAIL}
    before = attempts[-2] if len(attempts) > 1 else {}
    if last['code'] in WAITS and before.get('code') == last['code'] and before.get('model') != last['model']:
        return stop(f'Hai model liền nhau cùng {why}, có thể cả tài khoản: dừng, báo điều phối.')
    left = [c for c in candidates if c['model'] not in {a['model'] for a in attempts}]
    if not left: return stop('Không còn model dự phòng chưa thử: báo điều phối.')
    usable = [c for c in left if not c.get('collides')]       # writer and reviewer are never of one maker after a change
    if not usable: return stop('Model dự phòng còn lại đều cùng hãng với phía kia (viết hay soát): dừng, báo điều phối; lead hỏi cố vấn, không thống nhất thì hỏi chủ.')
    order = [c['model'] for c in candidates]                  # the numbers of --fallback
    shown = {'role': last.get('role'), 'from': last['model']}
    go = next((c['model'] for c in usable if c.get('equivalent') and (not bad or maker(c['model']) == maker(last['model']))), None)
    if go:
        n = order.index(go) + 1
        return dict(shown, step='switch', model=go, fallback=n, why=f'Ngang bậc theo bảng chủ duyệt: đổi ngay sang {go} (--fallback {n}), giữ vai.' + told + TAIL)
    numbers = dict(shown, step='consult', models=[c['model'] for c in usable], fallbacks=[order.index(c['model']) + 1 for c in usable])
    if bad and any(c.get('equivalent') for c in usable):      # a level model of another maker: the project's code would go to a new vendor, never by itself
        return dict(numbers, why='Đổi sang hãng khác vì câu trả lời hỏng thì không tự động: lead xem câu trả lời rồi quyết (từ chối vì nội dung thì không đổi), '
                                 'chọn thì gọi --fallback N kèm --reason; chưa chắc thì hỏi cố vấn, hỏi chủ.' + told + TAIL)
    note = ' Model ngang bậc còn lại trùng hãng với phía kia (viết hay soát).' if any(c.get('equivalent') for c in left) else ''
    return dict(numbers, why='Không có model ngang bậc dùng được: hỏi cố vấn rồi quyết, chọn thì gọi --fallback N kèm --reason; bất đồng thì hỏi chủ.' + note + told + TAIL)


def next_step(attempts, files, candidates, added=(), table=False):
    """`added`: names of the roles added to the block since the owner's approval (counted per plan, never per task: a new task id cannot restart the count)."""
    last = attempts[-1]
    candidates = [c for c in candidates if c.get('role') == last.get('role')]       # second line of defence: the ladder never hands the work to another role
    # a call that passed ends the task even at the sixth call: the six-call cap stops further calls after failures, it never turns a passing answer into a report
    # (pinned order of the checker interface: last code None -> done, then len >= MAX_CALLS -> report).
    if last['code'] is None: return {'step': 'done', 'why': 'Lần này đạt: việc xong.'}
    report = {'step': 'report', 'why': 'Báo điều phối: thang giao việc dừng ở đây, lead không viết thay.' + TAIL}
    if len(attempts) >= MAX_CALLS: return dict(report, why=f'Đã gọi {len(attempts)} lần: báo điều phối.' + TAIL)
    if table and last['code'] in WAITS: return _by_table(attempts, candidates)
    if last['code'] in ('error', 'out_of_scope', 'model_refused'):      # a refused model without the owner's table: the role stops with the CLI's own sentence
        said = f" Máy nói: {last['said']}" if last['code'] == 'model_refused' and last.get('said') else ''
        return dict(report, why=f'Lỗi {last["code"]}: báo điều phối ngay.' + said + TAIL)
    used = {a['model'] for a in attempts}

    def exhausted():      # no model left in the role: add a role of the same mode; when the role that ran dry was itself added, or enough were added, ask the owner
        if last.get('role') in added or len(added) >= MAX_ADDED:
            return {'step': 'ask-owner', 'why': 'Vai thêm cũng hết model, hoặc đã thêm đủ vai: hỏi chủ; không giao sang vai khác, lead không tự làm.'}
        return {'step': 'add-role', 'why': 'Vai hết model dự phòng: lead thêm một vai mới cùng chế độ qua sửa hợp đồng (plan amend); không giao sang vai khác, lead không tự làm.'}
    other = next((c for c in candidates if c['model'] not in used), None)
    switch = {'step': 'switch', 'role': last.get('role'), 'model': other['model'], 'why': 'Giữ vai, đổi sang mô hình chưa thử.'} if other else None
    if last['code'] == 'quota': return switch or exhausted()
    failed = 0
    for attempt in reversed(attempts):
        if attempt['code'] is None: break
        failed += not table or attempt['code'] not in WAITS       # with the table a call that never tried the work is not one of the three; without it, as before
    if failed == 1: return {'step': 'smaller', 'limit': max(LOWEST, (last['limit'] or START) // 2), 'why': 'Trượt một lần: xin giới hạn dòng nhỏ hơn.'}
    if failed == 2:
        if len(files) > 1: return {'step': 'split-files', 'why': 'Trượt hai lần liền: chia việc theo tệp.'}
        return {'step': 'split-lines', 'why': 'Trượt hai lần liền: chia việc theo đoạn dòng.'}
    if failed == 3: return _by_table(attempts, candidates) if table else switch or exhausted()
    return dict(report, why='Trượt bốn lần liền: báo điều phối.' + TAIL)
