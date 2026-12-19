"""slack_thread: the ledger's story of a task -> the lines of its Slack thread (who says it, picture, words, a key that stops a double send).

Part 1 builds only the machine's own words: Coordinator (approval, "Tới lượt bạn.", done or closed), Verifier · OneCrew (a command milestone) and
Independent Reviewer (a reviewer milestone). The sender name is `<English role>[ number] · <Engine> <model> (AI)`; the engine and the model come only from the
approved contract (assignment.roles, milestones[].verifier.config), never from this code. Nothing here reads free text of the ledger: a line is made of a
number, a time, a milestone code that passed slack_filter and fixed words. Part 2 adds the lines of the lead and of the roles in `_ai_lines`."""
import hashlib
import json

from . import slack_filter

ICON = {'PM': ':compass:', 'Developer': ':hammer_and_wrench:', 'Code Reviewer': ':mag:', 'Tester': ':test_tube:',
        'Independent Reviewer': ':mag_right:', 'Verifier': ':gear:', 'Coordinator': ':clipboard:'}
MACHINE = 'Verifier · OneCrew'          # the checking machine: no model, not an AI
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


def runner(engine, model):
    """'Kiro grok-4.7'; a Claude model loses its 'claude-' prefix; '' when the contract gives no model (nothing is guessed)."""
    if not isinstance(model, str) or not model: return ''
    name = engine if isinstance(engine, str) and engine else 'claude'
    short = model[len('claude-'):] if name == 'claude' and model.startswith('claude-') else model
    return f'{name.capitalize()} {short}'


def sender(group, number, who):
    """`Group[ number] · who (AI)`, or `Group[ number] (AI)` without a model; not cut (Slack refuses a name that is too long and the line is then marked failed)."""
    base = group + (f' {number}' if number else '')
    return f'{base} · {who} (AI)' if who else f'{base} (AI)'


def role_runner(contract, role):
    """The engine and model the contract gives to a role of its assignment, or ''."""
    for entry in ((contract or {}).get('assignment') or {}).get('roles') or []:
        if isinstance(entry, dict) and entry.get('name') == role: return runner(entry.get('engine'), entry.get('model'))
    return ''


def milestone_runner(contract, code):
    """The engine and model of the reviewer verifier of exactly this milestone code, or ''."""
    for entry in (contract or {}).get('milestones') or []:
        verifier = entry.get('verifier') if isinstance(entry, dict) else None
        if entry.get('id') == code and isinstance(verifier, dict) and verifier.get('type') == 'reviewer':
            config = verifier.get('config') or {}
            return runner(config.get('provider'), config.get('model'))
    return ''


def _key(story, *parts):
    """A key from the plan and the parts of the line; no name and no model in it, so a changed contract does not resend an old line."""
    return hashlib.sha256(json.dumps([story.get('plan'), *parts], ensure_ascii=False, default=str).encode('utf-8')).hexdigest()[:24]


def _line(story, who, group, text, *parts):
    return {'key': _key(story, *parts), 'who': who, 'icon': ICON[group], 'text': text}


def _at(iso):
    clock = slack_filter.clock(iso)
    return f' lúc {clock}' if clock else ''


def _ai_lines(story, contract):
    """Part 2: the lead's delegation, follow-up and messages, and the replies of the roles. Not built in part 1."""
    return []


TURN_WORDS = {'request': 'trả lời câu hỏi', 'owner_try': 'thử rồi nghiệm thu', 'accept': 'nghiệm thu', 'stopped': 'việc dừng, cần bạn xem'}


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _turn_text(need):
    """'Tới lượt bạn: <what>.' from the kind of the turn (a fixed table; the question and the invitation to try are never used); plain 'Tới lượt bạn.' when the kind is unknown."""
    kind = (need or {}).get('kind')
    if kind == 'approve': return f"Tới lượt bạn: duyệt bản {need['revision']}." if _int(need.get('revision')) else 'Tới lượt bạn: duyệt bản.'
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
    out, coordinator, total = [], 'Coordinator (AI)', {}
    for rnd in reversed(story.get('rounds') or []):                       # the story lists the newest round first
        for entry in rnd.get('entries') or []:
            kind = entry.get('kind')
            if kind == 'approval' and entry.get('by') != 'machine':
                revision = entry.get('revision')
                number = f' {revision}' if _int(revision) else ''
                out.append(_line(story, coordinator, 'Coordinator', f'Bạn đã duyệt bản{number}{_at(entry.get("at"))}.', 'appr', revision, entry.get('at')))
            elif kind in ('verdict', 'review'):
                runs = entry.get('runs') if _int(entry.get('runs')) and entry.get('runs') >= 1 else 1
                at_all = total[(rnd.get('key'), kind, entry.get('milestone'))] = total.get((rnd.get('key'), kind, entry.get('milestone')), 0) + runs   # runs added up inside the round
                code = slack_filter.milestone(entry.get('milestone'))
                if kind == 'verdict':
                    word = {'pass': 'đạt', 'fail': 'trượt'}.get(entry.get('result'), 'chưa có kết luận')
                    left = _repairs_left(checks, entry.get('milestone')) if entry.get('result') == 'fail' else None
                    tail = f', còn {left} lượt sửa' if left is not None else ''
                    out.append(_line(story, MACHINE, 'Verifier', f'{code} {word} (lần {at_all}){tail}.', 'ver', rnd.get('key'), entry.get('milestone'), entry.get('at'), at_all))
                else:
                    seen = {'pass': 'không thấy lỗi', 'fail': 'thấy lỗi, phải sửa'}.get(entry.get('result'), 'chưa có kết luận')   # never "đạt" or "trượt": only the machine says that
                    who = sender('Independent Reviewer', 0, milestone_runner(contract, entry.get('milestone')))
                    out.append(_line(story, who, 'Independent Reviewer', f'Soát độc lập {code} (AI): {seen}.', 'rev', rnd.get('key'), entry.get('milestone'), entry.get('at'), at_all))
    out.extend(_ai_lines(story, contract))
    for code in _owner_manual(contract, story, milestones):
        out.append(_line(story, coordinator, 'Coordinator', f'Bạn đã ghi {slack_filter.milestone(code)} đạt.', 'own', code))
    turn = story.get('turn') or {}
    if story.get('group') == 'done':
        text = 'Việc đã đóng' if root_status == 'closed' else 'Việc xong'
        text += _at(story.get('since')) + (': bạn đã nghiệm thu.' if root_status == 'accepted' else '.')
        out.append(_line(story, coordinator, 'Coordinator', text, 'done', story.get('since')))
    elif turn.get('who') == 'owner':
        found = next((n for n in needs or [] if isinstance(n, dict)), None)
        need = dict(found, _real=True) if found else {'kind': story.get('sub')}     # the kind of the turn: the ledger's need, else the story's own sub
        out.append(_line(story, coordinator, 'Coordinator', _turn_text(need), 'turn', *_turn_key(need, turn.get('since'))))     # one per turn; no mention in a thread
    return out


def status(story, name):
    """The one-line status of the head message; the name passed slack_filter.task_name."""
    name = slack_filter.task_name(name, None)
    if story.get('group') == 'done': return f"{name} · {story.get('subtitle') or 'xong'}"
    if (story.get('turn') or {}).get('who') == 'owner': return f"{name} · Đến lượt bạn · {story.get('subtitle') or ''}".rstrip(' ·')
    return f'{name} · AI đang làm'
