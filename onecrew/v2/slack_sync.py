"""slack_sync: one Slack thread per task, kept by the scheduled task; every message is sent at most once.

The table `threads.json` lives beside sent.json in slack_config.base_dir(state_root), outside the ledger. It is keyed by the task id and keeps, for each task:
the head message's `ts` and state (`head`: sending, sent, unknown), the hash of the status text, the day the thread was made, the last `last_update` seen, an
opening line not yet sent (`note`), and the state of every line key: sending, sent, unknown, failed, seeded. A message is marked `sending` BEFORE Slack is
called, so a run that dies in between leaves it `unknown` and it is never sent again; the head message follows the same rule. The ledger is only read, through
tracking.overview(comparison=False), tracking_rounds.story(comparison=False) and slack_thread.contract_for."""
import datetime
import hashlib
import json
import os
import time

from . import slack_config, slack_filter, slack_send, slack_thread

PER_LINE = ('msg_too_long', 'invalid_ts', 'cant_update_message', 'edit_window_closed')       # one line is refused: it is marked failed, the others go on
GONE = ('thread_not_found', 'message_not_found')                                                # the head message is gone: a new thread
ROLL_DAYS = 85                                  # the free plan hides messages after 90 days: a thread is renewed 5 days earlier
DONE = ('accepted', 'closed')
GAP = 1.1                                       # Slack allows about one message a second in a channel
PM = ('Lead (AI)', ':compass:')
COORDINATOR = ('Điều phối (AI)', ':clipboard:')
STATES = {'sent': 'đã gửi', 'seeded': 'seeded', 'failed': 'hỏng', 'unknown': 'không rõ', 'sending': 'không rõ'}


def _path(state_root):
    return slack_config.base_dir(state_root) / 'threads.json'


def _load(state_root):
    try:
        value = json.loads(_path(state_root).read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(state_root, table):
    path = _path(state_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(table, ensure_ascii=False), encoding='utf-8')
    os.replace(temporary, path)


def _hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _time(value):
    """An aware datetime from a datetime or an ISO text (a naive time is taken as local); now when it is neither."""
    if isinstance(value, str):
        try: value = datetime.datetime.fromisoformat(value)
        except ValueError: value = None
    if not isinstance(value, datetime.datetime): value = datetime.datetime.now()
    return value if value.tzinfo is not None else value.astimezone()


def _name(task, contract):
    return slack_filter.plain_name(task, slack_thread._blocked(contract))


def _fields(task):
    """The machine fields of a task of tracking.overview() that slack_thread.lines takes beside the story."""
    return {'root_status': task.get('root_status'), 'milestones': task.get('milestones'), 'checks': (task.get('situation') or {}).get('repairs'), 'needs': task.get('needs_user')}


def _lines(job):
    return slack_thread.lines(job['story'], job.get('contract'), job.get('root_status'), job.get('milestones'), job.get('checks'), job.get('needs'))


def jobs(state_root, now=None, only=None):
    """The tasks to sync now: not finished, or finished less than 24 hours ago and already holding a thread; and whose last_update changed since the last sync
    (or whose thread was just switched on again). Each job: task (the id the table is keyed by), plan, name, story, last_update, contract, root_status,
    milestones, checks, needs."""
    from . import tracking, tracking_rounds
    when, table, out = _time(now), _load(state_root), []
    for project in tracking.overview(state_root, comparison=False).get('projects') or []:
        for task in project.get('tasks') or []:
            key, plan, at = task.get('id'), task.get('plan') or task.get('id'), (task.get('last_update') or {}).get('at')
            if only is not None and key != only: continue
            if task.get('root_status') in DONE:
                try:
                    recent = bool(at) and when - _time(at) <= datetime.timedelta(hours=24)
                except (TypeError, ValueError):
                    recent = False
                if key not in table or not recent: continue
            entry = table.get(key) or {}
            if only is None and at and entry.get('seen') == at and not entry.get('reseed'): continue
            story = _story(state_root, tracking_rounds, task, plan)
            if story is None: continue
            contract = slack_thread.contract_for(state_root, plan)
            out.append(dict(_fields(task), task=key, plan=plan, name=_name(task, contract), story=story, last_update=at, contract=contract))
    return out


def _story(state_root, tracking_rounds, task, plan):
    """The story of one task, or None when it has none or cannot be read (a name in two projects, a broken ledger): that task is left out, the others go on."""
    try:
        return tracking_rounds.story(state_root, plan, project_id=task.get('project_id'), comparison=False)
    except Exception:                    # noqa: BLE001
        return None


def reseed(state_root, channel=None, before=None):
    """After the thread sync is switched on again: every task already in the table is marked, and its next sync seeds the lines it holds (nothing is sent back).
    A thread made in another channel than `channel` (before: the channel of entries that do not say) is forgotten: the next reminder or line makes a new one there."""
    table = _load(state_root)
    for entry in table.values():
        if not isinstance(entry, dict): continue
        entry['reseed'] = True
        if channel and entry.get('channel', before) not in (None, channel):
            entry.pop('ts', None)
            entry.pop('head', None)
    if table: _save(state_root, table)


def stamp(state_root, channel):
    """An older version wrote no channel: those threads are in `channel`, written down before a setup changes it."""
    table = _load(state_root)
    old = [e for e in table.values() if isinstance(e, dict) and 'channel' not in e]
    for entry in old: entry['channel'] = channel
    if old: _save(state_root, table)


def forget(state_root, task_id):
    """The head of this task's thread is gone: only its own ts is dropped, the next message makes a new thread. The other threads stay."""
    table = _load(state_root)
    entry = table.get(task_id)
    if isinstance(entry, dict):
        entry.pop('ts', None)
        entry.pop('head', None)
        _save(state_root, table)


def temporary(error):
    """True when the next run may get through: a rate limit, or a file of this machine that could not be used. Anything else is a refusal."""
    return isinstance(error, (slack_send.RateLimited, OSError)) or (isinstance(error, slack_send.SendError) and 'ratelimited' in str(error))


def thread(state_root, client, channel, task_id, now=None):
    """The task's thread ts, its waiting lines sent first. None: refused, no story, or the head is unknown. A temporary() error is raised."""
    if (_load(state_root).get(task_id) or {}).get('head') in ('sending', 'unknown'): return None
    try:
        sync(state_root, client, channel, jobs(state_root, now, only=task_id), now=now, limit=10, reminded=True)
    except Exception as error:  # noqa: BLE001
        if temporary(error): raise
    entry = _load(state_root).get(task_id) or {}
    if entry.get('channel', channel) != channel: return None
    return entry.get('ts') if entry.get('head') == 'sent' else None


def _head(state_root, table, plan, t, client, channel, head, when, note, pause, sent, keys=None):
    """Post a new head message, at most once: `sending` is saved first; an unknown outcome is kept as `head: unknown` and never posted again (the task then waits
    for the owner to look); a refusal before it arrived drops a new task's entry (the next run opens it again) or restores an old one. The opening line is kept
    in t['note'] and goes through the same line mechanism as every other line. Returns 1, the messages sent."""
    old = dict(t)
    t.update(head='sending', made=when.isoformat(), status=_hash(head))
    if keys is not None: t['keys'] = keys                 # kept before anything is sent: a failure later never sends the old lines back
    t.pop('ts', None)
    _save(state_root, table)
    try:
        if sent: pause(GAP)
        ts = slack_send.post(client, channel, head, username=PM[0], icon_emoji=PM[1])
    except slack_send.SendError as error:
        if error.unknown_outcome:
            t['head'] = 'unknown'
            _save(state_root, table)
            return 1
        t.clear(); t.update(old)
        if 'ts' not in t: del table[plan]
        _save(state_root, table)
        raise
    t.update(ts=ts, channel=channel, head='sent', note={'key': 'open:' + ts, 'text': note})
    _save(state_root, table)
    return 1


def _update(state_root, table, plan, t, client, channel, head, when, pause, sent, limit):
    """Change the head message's text in place; a gone head makes a new thread; a refused edit is dropped (the text is display only). Returns messages sent."""
    new = _hash(head)
    if t.get('status_sending') != new:
        t['status_sending'] = new                            # the claim is saved before Slack is called: a run that dies in between never edits the same text twice
        _save(state_root, table)
        try:
            slack_send.update(client, channel, t['ts'], head)
            t['status'] = new
        except slack_send.SendError as error:
            if error.unknown_outcome or any(code in str(error) for code in PER_LINE):
                t['status'] = new                            # may have arrived, or Slack refuses this edit: not tried again with the same text
            else:
                t.pop('status_sending', None)                # refused before it arrived: tried again next run
                _save(state_root, table)
                if any(code in str(error) for code in GONE):
                    if sent >= limit: return 0               # a new thread counts against the limit: it waits for the next run
                    return _head(state_root, table, plan, t, client, channel, head, when, 'Luồng mới: tin cũ không còn.', pause, sent)
                raise
    else:
        t['status'] = new                                    # a claim from a run that died: counted as edited
    t.pop('status_sending', None)
    _save(state_root, table)
    return 0


def sync(state_root, client, channel, jobs, now=None, limit=20, pause=time.sleep, reminded=False):
    """Send the new lines of each job, in order; at most `limit` messages a run (the head and the opening line count), `pause(1.1)` between two.
    Counts: sent, seeded, failed, unknown, updated.

    A general Slack error (token, scope, channel, rate) stops the run and the line is sent next time; an error of one line marks that line failed and goes on."""
    when = _time(now)
    table, sent, out = _load(state_root), 0, {'sent': 0, 'seeded': 0, 'failed': 0, 'unknown': 0, 'updated': 0}
    for job in jobs:
        plan, head = job['task'], slack_thread.status(job['story'], job['name'])
        lines = _lines(job)
        said = {x['key'] for x in lines if reminded and x.get('turn')}
        lines = [x for x in lines if x['key'] not in said]
        t = table.get(plan)
        if t is not None and t.get('head') in ('sending', 'unknown'): continue     # a head that may or may not have arrived is never posted again
        if t is not None and t.get('channel', channel) != channel: t.pop('ts', None)
        if t is None or 'ts' not in t:
            if sent >= limit: continue                                     # no new thread when the limit is reached: it waits for the next run
            t = table.setdefault(plan, {'keys': {}})
            sent += _head(state_root, table, plan, t, client, channel, head, when, 'Luồng bắt đầu từ lúc bật.', pause, sent, {x['key']: 'seeded' for x in lines})
            if t.get('head') == 'unknown': out['unknown'] += 1; continue
            out['seeded'] += len(lines)                                    # `seen` is written only when every message of the task has gone (below)
        elif t.get('reseed'):
            for x in lines: t['keys'].setdefault(x['key'], 'seeded')       # switched on again: what the story holds now is not sent back
            t.pop('reseed')
            _save(state_root, table)
        if when - _time(t.get('made')) > datetime.timedelta(days=ROLL_DAYS):
            if sent < limit:
                sent += _head(state_root, table, plan, t, client, channel, head, when, 'Luồng mới: luồng cũ quá 85 ngày.', pause, sent)
                if t.get('head') == 'unknown': out['unknown'] += 1; continue
        elif t.get('status') != _hash(head):
            before = (t.get('status'), t.get('made'))
            sent += _update(state_root, table, plan, t, client, channel, head, when, pause, sent, limit)
            if t.get('status') != before[0] and t.get('made') == before[1]: out['updated'] += 1      # a new thread is not an edit
            if t.get('head') == 'unknown': out['unknown'] += 1; continue

        def pending():
            note = t.get('note')
            first = [{'key': note['key'], 'text': note['text'], 'who': COORDINATOR[0], 'icon': COORDINATOR[1]}] if note and note['key'] not in t['keys'] else []
            return first + [x for x in lines if x['key'] not in t['keys']]
        stopped = False
        while True:
            todo = pending()
            if not todo: break
            if sent >= limit:
                stopped = True
                break
            line = todo[0]
            t['keys'][line['key']] = 'sending'
            _save(state_root, table)
            if sent: pause(GAP)
            sent += 1
            try:
                slack_send.post(client, channel, line['text'], thread_ts=t['ts'], username=line['who'], icon_emoji=line['icon'])
            except slack_send.SendError as error:
                if any(code in str(error) for code in GONE) and not error.unknown_outcome:
                    del t['keys'][line['key']]                             # the head is gone: a new thread, then this line again (it did not arrive)
                    _save(state_root, table)
                    if sent >= limit:                                      # the new head counts against the limit: the line stays pending for the next run
                        stopped = True
                        break
                    sent += _head(state_root, table, plan, t, client, channel, head, when, 'Luồng mới: tin cũ không còn.', pause, sent)
                    if t.get('head') == 'unknown': out['unknown'] += 1
                    if t.get('head') != 'sent': break
                    continue
                if error.unknown_outcome:
                    t['keys'][line['key']] = 'unknown'; out['unknown'] += 1
                elif any(code in str(error) for code in PER_LINE):
                    t['keys'][line['key']] = 'failed'; out['failed'] += 1
                else:
                    del t['keys'][line['key']]       # refused before it arrived (token, scope, channel, rate): the line goes again next run
                    _save(state_root, table)
                    raise
            else:
                t['keys'][line['key']] = 'sent'; out['sent'] += 1
            if t.get('note') and t['note']['key'] == line['key']: t.pop('note')
            _save(state_root, table)
        if not stopped and t.get('head') == 'sent': t['seen'] = job.get('last_update')
        _save(state_root, table)
    return out


def preview(state_root):
    """Every thread line of every task with its label, picture and state; no network, no token, and nothing written (the table and the ledger are only read)."""
    from . import tracking, tracking_rounds
    table, out = _load(state_root), []
    for project in tracking.overview(state_root, comparison=False).get('projects') or []:
        for task in project.get('tasks') or []:
            plan = task.get('plan') or task.get('id')
            story = _story(state_root, tracking_rounds, task, plan)
            if story is None: continue
            entry = table.get(task.get('id'))
            keys = (entry or {}).get('keys') or {}
            lost = (entry or {}).get('head') in ('sending', 'unknown')           # the head may or may not have arrived: nothing more is sent
            job = dict(_fields(task), story=story, contract=slack_thread.contract_for(state_root, plan))
            out.append({'task': task.get('id'), 'status': slack_thread.status(story, _name(task, job['contract'])),
                        'lines': [{'who': x['who'], 'icon': x['icon'], 'text': x['text'],
                                   'state': STATES.get(keys.get(x['key']), 'không rõ' if lost else 'sẽ gửi') if entry is not None and ('ts' in entry or lost) else 'seeded'}
                                  for x in _lines(job)]})
    return out


def counts(state_root):
    """The thread lines by state, for `slack status`: sent, seeded, failed, unknown (a line still `sending`, and a head that may not have arrived, are unknown). No network, no token."""
    out = {'sent': 0, 'seeded': 0, 'failed': 0, 'unknown': 0}
    for entry in _load(state_root).values():
        entry = entry if isinstance(entry, dict) else {}
        if entry.get('head') in ('sending', 'unknown'): out['unknown'] += 1
        for state in (entry.get('keys') or {}).values():
            key = 'unknown' if state in ('sending', 'unknown') else state
            if key in out: out[key] += 1
    return out
