"""slack_thread: the ledger's story of a task -> the lines of its Slack thread (who says it, picture, words, a key that stops a double send).

The sender is a short role name ('Lead (AI)', 'Dev 2 (AI)'): no engine and no model. The words of the lead and of the roles pass slack_filter.words
(a key drops the sentence; a path, a code or a model name hides only that word); a line without words is not made. Nothing is written to the ledger."""
import hashlib
import json

from . import slack_filter

ICON = {'PM': ':compass:', 'Developer': ':hammer_and_wrench:', 'Code Reviewer': ':mag:', 'Tester': ':test_tube:',
        'Independent Reviewer': ':mag_right:', 'Verifier': ':gear:', 'Coordinator': ':clipboard:'}
MACHINE = 'Máy kiểm'                    # the checking machine: no model, not an AI
DONE = ('accepted', 'closed')


def contract_for(state_root, plan):
    """The contract of the newest APPROVED revision of a task, read-only (the way the task page reads `assignment`); None when there is none or it cannot be read."""
    try:
        from . import plan as plans, tracking, tracking_rounds
        reader, source = tracking._source(state_root)
        if source['status'] != 'ok': return None
        with reader.transaction() as conn:
            if conn is None: return None
            row = tracking._find(conn, reader, plan, None)
            joined = tracking._Joined(reader.state_root, row['project_id'], row['project_path'], conn)
            state = plans.derive(joined, conn, row['request_key'])
            approved = tracking_rounds._approvals(state, tracking_rounds._events(conn, row['id']))
            return tracking_rounds._contracts(joined, state).get(max(approved)) if approved else None
    except Exception:                    # noqa: BLE001 - no contract is a valid answer: the names then carry no engine and no model
        return None


SHORT = {'PM': 'Lead', 'Developer': 'Dev', 'Code Reviewer': 'Tech Lead', 'Tester': 'Tester', 'Independent Reviewer': 'Soát độc lập', 'Coordinator': 'Điều phối'}
OTHER = 'Phiên khác (AI)'


def sender(group, number):
    """The short role name of a group, numbered when the group holds more than one: 'Dev 2 (AI)'. No engine and no model in a name."""
    base = SHORT.get(group, group)
    return f'{base} {number} (AI)' if number else f'{base} (AI)'


def _key(story, *parts):
    """A key from the plan and the parts of the line; no name and no model in it, so a changed contract does not resend an old line."""
    return hashlib.sha256(json.dumps([story.get('plan'), *parts], ensure_ascii=False, default=str).encode('utf-8')).hexdigest()[:24]


def _line(story, who, group, text, *parts):
    return {'key': _key(story, *parts), 'who': who, 'icon': ICON[group], 'text': text}


def _at(iso):
    clock = slack_filter.clock(iso)
    return f' lúc {clock}' if clock else ''


WRITER, REVIEW, TEST = ('back-end', 'front-end', 'dev', 'coder', 'lap-trinh'), ('reviewer', 'soat', 'review'), ('tester', 'chay-kiem', 'test', 'qa')
PM = 'Lead (AI)'


def _group(role):
    """The group of a role name of the contract: review words, then test words, else Developer (a name that matches nothing is a Developer too)."""
    name = str(role or '').casefold()
    if any(w in name for w in REVIEW): return 'Code Reviewer'
    if any(w in name for w in TEST): return 'Tester'
    return 'Developer'


def _names(story, contract):
    """{role name: (sender name, short name)}: the roles the story hands work to (oldest first), numbered inside a group that holds more than one."""
    seen = {}
    for rnd in reversed(story.get('rounds') or []):
        for entry in rnd.get('entries') or []:
            if entry.get('kind') == 'delegation':
                roles = seen.setdefault(_group(entry.get('role')), [])
                if entry.get('role') not in roles: roles.append(entry.get('role'))
    out = {}
    for group, roles in seen.items():
        for i, role in enumerate(roles):
            number = i + 1 if len(roles) > 1 else 0
            out[role] = (sender(group, number), f'{SHORT[group]} {number}' if number else SHORT[group])
    return out


def _who(names, contract_less_role):
    """(sender name, short name) of a role: from the table, else a Developer/Reviewer/Tester with no number and no model."""
    if contract_less_role in names: return names[contract_less_role]
    group = _group(contract_less_role)
    return sender(group, 0), SHORT[group]


def _blocked(contract):
    """The engine and model strings of this contract (roles and milestone verifiers): they never appear in the words of a line."""
    found = []
    for role in ((contract or {}).get('assignment') or {}).get('roles') or []:
        if isinstance(role, dict): found += [role.get('engine'), role.get('model')]
    for entry in (contract or {}).get('milestones') or []:
        config = ((entry.get('verifier') if isinstance(entry, dict) else None) or {}).get('config') or {}
        found += [config.get('provider'), config.get('model')]
    return tuple(sorted({x.casefold() for x in found if isinstance(x, str) and x}))


def blocked_for(state_root, plan):
    """The engine and model strings of a task's contract, for its name and its steps."""
    return _blocked(contract_for(state_root, plan))


def _said(item, blocked):
    """'Kết quả: ...' from the reply's result line, the one sentence of a role that is copied; else that it answered. Its other words stay on the machine."""
    value = item.get('text') if isinstance(item.get('text'), dict) else {}
    said = slack_filter.words(value.get('text'), blocked)
    if said:      # `raw`: not the one result line but the reply's own words, which may hold the lines after it
        return REPLIED if value.get('raw') else said if said.startswith('Kết quả:') else 'Kết quả: ' + said
    text = value.get('text')      # doubtful: say that it answered; a key, an e-mail or nothing readable: no line, as before
    return REPLIED if isinstance(text, str) and not slack_filter.secret(text) and slack_filter.doubtful(text) else None


REPLIED = 'Đã trả lời; xem trên trang theo dõi.'


def _ai_entry(story, rnd, entry, names, blocked, index):
    """The lines of the lead and of the roles for one delegation or message of the story. A line without words is not made."""
    out, key = [], rnd.get('key')

    def add(who, group, text, *parts):
        if text: out.append(_line(story, who, group, text, *parts))

    def led(prefix, value):
        said = slack_filter.words(value, blocked)
        return f'{prefix}: {said}' if said else None
    if entry.get('kind') == 'delegation':
        role = entry.get('role')
        who, short = _who(names, role)
        group = _group(role)
        label = entry.get('label') if isinstance(entry.get('label'), str) else ''
        label = '' if slack_filter.secret(label) else ' '.join(w for w in label.split() if 'engine-role:' not in w.casefold())
        add(PM, 'PM', led(f'Giao {short}', label) or f'Giao {short} một việc.', 'del', key, entry.get('start') or entry.get('at'), role)
        for i, item in enumerate(entry.get('items') or []):
            if item.get('kind') == 'reply':
                add(who, group, _said(item, blocked), 'rep', key, item.get('at'), role, i)
            elif item.get('kind') == 'followup':
                add(PM, 'PM', f'Nhắn thêm {short}.', 'fol', key, item.get('at'), role, i)
    elif entry.get('side') == 'role':
        role = entry.get('from')
        who, short = _who(names, role)
        add(who, _group(role), _said(entry, blocked), 'msg', key, index, entry.get('at'), role)
    else:
        to = entry.get('to')
        where = _who(names, to)[1] if to in names else 'Lead' if to == 'Lead' else 'phiên khác'
        lead = entry.get('side') == 'lead'
        add(PM if lead else OTHER, 'PM' if lead else 'Coordinator', f'Gửi {where} một tin.', 'msg', key, index, entry.get('at'), 'lead')
    return out


TURN_WORDS = {'request': 'trả lời câu hỏi', 'owner_try': 'thử rồi nghiệm thu', 'accept': 'nghiệm thu', 'stopped': 'việc dừng, cần bạn xem', 'worker_silent': 'trợ lý im lặng giữa lượt, xem phiên đó'}


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _turn_text(need):
    """'Tới lượt bạn: <what>.' from the kind of the turn (a fixed table; the question and the invitation to try are never used); plain 'Tới lượt bạn.' when the kind is unknown."""
    kind = (need or {}).get('kind')
    if kind == 'approve': return f"Tới lượt bạn: duyệt bản {need['revision']}." if _int(need.get('revision')) else 'Tới lượt bạn: duyệt bản.'
    if kind == 'worker_silent': return 'Trợ lý im lặng giữa lượt, xem phiên đó.'     # an alarm, not a turn
    return f'Tới lượt bạn: {TURN_WORDS[kind]}.' if kind in TURN_WORDS else 'Tới lượt bạn.'


def _repairs_left(repairs, code):
    """The repair rounds left of milestone `code`, from the task's situation.repairs {used, max, left, milestone}; None when it is about another milestone."""
    if isinstance(repairs, dict) and repairs.get('milestone') == code and _int(repairs.get('left')): return repairs['left']
    return None


def _turn_key(need, since):
    """The key part of an owner turn, as the phone bell keys it (kind, revision, milestone or id or source), so one turn is one line; (kind, since) without a need."""
    if not need.get('_real'): return [need.get('kind'), since]
    kind = need.get('kind')
    detail = need.get('source') if kind == 'stopped' else (need.get('milestone') if kind == 'owner_try' else None) or need.get('id') or need.get('request_id')
    return [kind, need.get('revision'), detail]


def _owner_manual(contract, story, milestones):
    """Ids of the passed milestones the owner recorded by hand: the contract says owner-manual; when it does not name the milestone, one that passed and has no
    machine or reviewer check in the story (an owner-manual check has no entry there)."""
    kinds = {m.get('id'): (m.get('verifier') or {}).get('type') for m in (contract or {}).get('milestones') or [] if isinstance(m, dict)}
    checked = {e.get('milestone') for r in story.get('rounds') or [] for e in r.get('entries') or [] if e.get('kind') in ('verdict', 'review')}
    return [m['id'] for m in milestones or [] if isinstance(m, dict) and m.get('state') == 'passed' and isinstance(m.get('id'), str)
            and (kinds[m['id']] == 'owner-manual' if m['id'] in kinds else m['id'] not in checked)]


def lines(story, contract=None, root_status=None, milestones=None, checks=None, needs=None):
    """The thread lines of a story, oldest first: [{'key', 'who', 'icon', 'text'}].

    The story is the only required input. The rest are the machine fields of the task in tracking.overview(), all optional: root_status ('accepted' or 'closed')
    words the closing line; milestones ([{'id', 'state'}]) give "Bạn đã ghi M2 đạt."; checks (the task situation.repairs) give ", còn n lượt sửa" on a failed check
    (the text only, never the key); needs (needs_user) gives the kind of the owner's turn."""
    out, coordinator, total, names, blocked = [], 'Điều phối (AI)', {}, _names(story, contract), _blocked(contract)
    said = set()
    for rnd in reversed(story.get('rounds') or []):                       # the story lists the newest round first
        for index, entry in enumerate(rnd.get('entries') or []):
            kind = entry.get('kind')
            if kind in ('delegation', 'message'):
                for x in _ai_entry(story, rnd, entry, names, blocked, index):
                    if (rnd.get('key'), x['who'], x['text']) in said: continue
                    said.add((rnd.get('key'), x['who'], x['text']))
                    out.append(x)
            elif kind == 'approval' and entry.get('by') != 'machine':
                revision = entry.get('revision')
                number = f' {revision}' if _int(revision) else ''
                out.append(_line(story, coordinator, 'Coordinator', f'Bạn đã duyệt bản{number}{_at(entry.get("at"))}.', 'appr', revision, entry.get('at')))
            elif kind in ('verdict', 'review'):
                runs = entry.get('runs') if _int(entry.get('runs')) and entry.get('runs') >= 1 else 1
                at_all = total[(rnd.get('key'), kind, entry.get('milestone'))] = total.get((rnd.get('key'), kind, entry.get('milestone')), 0) + runs   # runs added up inside the round
                code = slack_filter.step_words(entry.get('milestone'))
                if kind == 'verdict':
                    word = {'pass': 'đạt', 'fail': 'trượt, làm lại'}.get(entry.get('result'), 'chưa có kết luận')
                    left = _repairs_left(checks, entry.get('milestone')) if entry.get('result') == 'fail' else None
                    tail = f', còn được sửa {left} lần' if left is not None else ''
                    out.append(_line(story, MACHINE, 'Verifier', f'{code.capitalize()} {word} (lần {at_all}{tail}).', 'ver', rnd.get('key'), entry.get('milestone'), entry.get('at'), at_all))
                else:
                    seen = {'pass': 'không thấy lỗi', 'fail': 'thấy lỗi, phải sửa'}.get(entry.get('result'), 'chưa có kết luận')   # never "đạt" or "trượt": only the machine says that
                    out.append(_line(story, sender('Independent Reviewer', 0), 'Independent Reviewer', f'Soát {code}: {seen}.', 'rev', rnd.get('key'), entry.get('milestone'), entry.get('at'), at_all))
    for code in _owner_manual(contract, story, milestones):
        out.append(_line(story, coordinator, 'Coordinator', f'Bạn đã ghi {slack_filter.step_words(code)} đạt.', 'own', code))
    turn = story.get('turn') or {}
    if story.get('group') == 'done':
        text = 'Việc đã đóng' if root_status == 'closed' else 'Việc xong'
        text += _at(story.get('since')) + (': bạn đã nghiệm thu.' if root_status == 'accepted' else '.')
        out.append(_line(story, coordinator, 'Coordinator', text, 'done', story.get('since')))
    elif turn.get('who') == 'owner':
        held = [n for n in needs or [] if isinstance(n, dict) and n.get('kind') == 'approve' and n.get('held') is True]   # THONGNHAT: the review is open
        found = next((n for n in needs or [] if isinstance(n, dict) and not any(n is h for h in held)), None)
        need = dict(found, _real=True) if found else {'kind': story.get('sub')}     # the kind of the turn: the ledger's need, else the story's own sub
        if found or not held:                                                       # only held approvals wait: no turn line until the last one is reviewed
            out.append(dict(_line(story, coordinator, 'Coordinator', _turn_text(need), 'turn', *_turn_key(need, turn.get('since'))), turn=True))
    return out


def status(story, name):
    """The one-line status of the head message; the name passed slack_filter.plain_name."""
    name = name or 'Việc'                   # already plain words (slack_filter.plain_name)
    turn = story.get('turn') or {}
    if story.get('group') == 'done':
        clock = slack_filter.clock(story.get('since'))
        return f'{name} · xong lúc {clock}' if clock else f'{name} · xong'
    if turn.get('who') == 'owner':                  # fixed words and a time made by the machine; the story's own subtitle text is not copied
        clock = slack_filter.clock(turn.get('since') or story.get('since'))
        return f'{name} · Đến lượt bạn' + (f' · chờ bạn từ {clock}' if clock else '')
    return f'{name} · AI đang làm'
