"""slack_board: the one pinned message of the main channel (who waits for the owner, what runs, what is stuck, how many were done today).

Plain words only: names are already filtered (slack_filter.plain_name). Nothing is written to the ledger; the board is sent through slack_send."""
import datetime
import hashlib

from . import slack_filter, slack_send

GROUPS = ('wait', 'doing', 'stuck', 'done')
MAX_LINES = 8
BELL_MAX = 100
STUCK_DAYS = 2
LABEL = {'wait': '🟡 CHỜ BẠN', 'doing': '▶ AI ĐANG LÀM', 'stuck': '⛔ KẸT'}
DONE = ('accepted', 'closed')


def _t(x):
    """An aware time from an ISO text (a naive one is local time), or None when it is not a time: a bad time never stops the board."""
    try:
        return datetime.datetime.fromisoformat(x).astimezone()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def classify(task, now):
    s = task.get('state')
    if s == 'done':
        return 'done'
    if s == 'wait_owner':
        return 'wait'
    if s == 'blocked':
        return 'stuck'
    since = _t(task.get('since'))
    if s == 'running' and since and _t(now) - since >= datetime.timedelta(days=STUCK_DAYS):
        return 'stuck'
    return 'doing'


def _item(task, group, now):
    base = f"   • {task['name']}"
    if group == 'wait':
        link = f" · <{task['link']}|mở luồng>" if task.get('link') else ''
        return base + f" · {task.get('action', 'tới lượt bạn')}, ~{task.get('minutes', 5)} phút{link}"
    if group == 'stuck':
        since = _t(task.get('since'))
        since = since.strftime('%d/%m') if since else '?'
        return base + f" · {task.get('reason') or 'chưa ai nhận'}, đứng từ {since}"
    return base


def board(tasks, now):
    groups = {g: [] for g in GROUPS}
    for t in tasks:
        groups[classify(t, now)].append(t)
    head = f"OneCrew · cập nhật {_t(now).strftime('%H:%M')}"
    done_n = len(groups['done'])
    tail = [f'✅ Xong hôm nay: {done_n} việc'] if done_n else []
    order = ['wait', 'stuck', 'doing']
    budget = MAX_LINES - 1 - len(tail)
    shown = {g: list(groups[g]) for g in order}
    cut = {g: 0 for g in order}

    def used():
        return sum((1 if (shown[g] or cut[g]) else 0) + len(shown[g]) for g in order)
    while used() > budget:
        g = max(('doing', 'stuck'), key=lambda name: len(shown[name]))
        if not shown[g]: g = 'wait'
        shown[g].pop(); cut[g] += 1
    lines = [head]
    for g in ('wait', 'doing', 'stuck'):
        if not shown[g] and not cut[g]:
            continue
        extra = f' (còn {cut[g]})' if cut[g] else ''
        lines.append(LABEL[g] + extra)
        lines += [_item(t, g, now) for t in shown[g]]
    return '\n'.join(lines + tail)


def tasks_from_overview(overview, now, link=None, blocked=None):
    """tracking.overview() -> [task] with state done (today), wait_owner, blocked or running."""
    from .slack_turns import KINDS  # late: it imports this module
    out, today = [], _t(now).date()
    for project in (overview or {}).get('projects') or []:
        for task in project.get('tasks') or []:
            at = (task.get('last_update') or {}).get('at')
            if task.get('root_status') == 'unknown': continue
            item = {'since': at}
            needs = [n for n in (task.get('needs_user') or []) if isinstance(n, dict) and n.get('kind') in KINDS and not (n.get('kind') == 'approve' and n.get('held'))]
            repairs = (task.get('situation') or {}).get('repairs') or {}
            if task.get('root_status') in DONE:
                ended = _t(at)
                if not ended or ended.date() != today: continue
                item.update(state='done')
            elif needs:
                kind = needs[0]['kind']
                action = (slack_filter.silent_words(needs[0].get('asked_at')) if kind == 'worker_silent'     # an alarm, not a turn
                          else 'tới lượt bạn ' + slack_filter.doing(kind, needs[0].get('revision')))
                item.update(state='wait_owner', action=action, minutes=slack_filter.minutes(kind),
                            link=link(task.get('id')) if link else None)
            elif (task.get('status') or {}).get('kind') == 'blocked' or (repairs.get('max') and repairs.get('left') == 0):
                item.update(state='blocked', reason='đã dừng, chưa ai nhận')
            else:
                item.update(state='running')
            item['name'] = slack_filter.plain_name(task, blocked(task) if blocked else ())
            out.append(item)
    return out


def thread_link(channel, ts):
    return f"https://slack.com/archives/{channel}/p{ts.replace('.', '')}"


def bell(code, action, minutes):
    tail = f' · ~{minutes} phút'
    room = BELL_MAX - len(code) - 3 - len(tail)
    if len(action) > room:
        action = action[:room - 1] + '…'
    return f'{code} · {action}{tail}'


def _unpin_old(client, channel, state):
    """Unpin the old board; another refusal is raised."""
    try:
        slack_send.unpin(client, channel, state['ts'])
    except slack_send.SendError as error:
        if any(code in str(error) for code in ('no_pin', 'message_not_found', 'channel_not_found', 'not_in_channel')): return
        if state.get('pin') == 'failed' and 'missing_scope' in str(error): return
        raise


def _pin(client, channel, state):
    """Pin the board once; a rate limit or a lost answer leaves it for the next run."""
    if state.get('pin'): return
    try:
        slack_send.pin(client, channel, state['ts'])
    except slack_send.SendError as error:
        if 'already_pinned' not in str(error):
            if not (error.unknown_outcome or isinstance(error, slack_send.RateLimited) or 'ratelimited' in str(error)): state['pin'] = 'failed'
            return
    state['pin'] = 'ok'


def sync_board(state, client, channel, text, save):
    """Post once, pin, then edit in place. A post is claimed with save() first: unsent is retried, unknown repeated once."""
    h = hashlib.sha256(text.partition('\n')[2].encode('utf-8')).hexdigest()   # not the time line
    old = state.get('channel', channel)
    if old != channel:
        if state.get('ts'): _unpin_old(client, old, state)
        state.clear()    # an unknown post there does not hold the new channel
    waiting = state.get('posting')
    if waiting:
        if state.get('again'): return
        state['again'] = True
    if state.get('ts'):
        if state.get('hash') == h: return _pin(client, channel, state)
        try:
            slack_send.update(client, channel, state['ts'], text)
            state['hash'] = h
            return _pin(client, channel, state)
        except slack_send.SendError as error:
            if any(code in str(error) for code in ('cant_update_message', 'edit_window_closed')):
                _unpin_old(client, channel, state)
            elif 'message_not_found' not in str(error): raise      # only a board known to be gone is posted again
            state.pop('ts')
    state.update(posting=True, channel=channel)
    save()
    try:
        state['ts'] = slack_send.post(client, channel, text)
    except slack_send.SendError as error:
        if error.unsent and waiting: state.pop('again')     # the repeat is still owed
        elif error.unsent or not error.unknown_outcome:
            state.pop('posting')
            state.pop('again', None)
        raise
    state.pop('posting')
    state.pop('again', None)
    state['hash'] = h
    state.pop('pin', None)
    save()
    _pin(client, channel, state)
