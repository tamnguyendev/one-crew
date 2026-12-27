'''slack_turns: which things wait for the owner, the message strings built from them, the table of what was already sent, the send loop and the scheduled task.

Reads the ledger only through tracking.overview and writes nothing to it. The only files written are the sent table and its lock, in slack_config's folder.'''
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ElementTree

from . import slack_config, slack_filter, slack_send
from ..ledger import LedgerError

TASK_NAME = 'OneCrew Slack bell'
KINDS = frozenset({'request', 'approve', 'stopped', 'accept', 'owner_try', 'worker_silent'})
NO_WINDOW = 0x08000000      # CREATE_NO_WINDOW
NOT_RUN = 'Không chạy được schtasks để xoá tác vụ hẹn giờ Slack'
SENT_VERSION = 1
LOCK = 'run.lock'
SUMMARIES = frozenset({'none', 'sending', 'sent', 'unknown', 'failed', 'skipped', 'dropped'})
STATES = frozenset({'sending', 'sent', 'unknown', 'failed', 'dropped', 'seeded', 'partial'})      # partial: the private message is out, the channel one was refused by a 429 and is still to send
CODE_IN_TEXT = re.compile(r'\(mã lỗi ([a-z_]+)\)')
NO_CONFIG = 'Chưa cấu hình Slack: chạy slack setup trước'
BAD_TABLE = 'Bảng Slack đã gửi bị hỏng, nên không gửi gì thêm: chạy slack forget rồi slack setup'
NOT_SAVED = 'Không ghi được bảng Slack đã gửi'
NOT_LOCKED = 'Không khoá được lần chạy Slack'
NOT_CREATED = 'Không tạo được tác vụ hẹn giờ Slack'
NO_WINDOWLESS = 'Không có pythonw.exe cạnh trình thông dịch, nên không tạo tác vụ chạy ẩn'


def _at(task):
    update = task.get('last_update')
    return update.get('at') if isinstance(update, dict) else None


def needs(state_root, now=None):
    """What waits for the owner now: one dict per need (key, kind, task_id, number, title, revision, milestone, since), sorted by (task_id, kind)."""
    from . import tracking
    overview = tracking.overview(state_root, comparison=False)
    found, seen, number = [], set(), 0
    root = os.path.normcase(os.path.abspath(str(state_root)))
    for project in overview.get('projects') or []:
        for task in project.get('tasks') or []:
            number += 1
            for need in task.get('needs_user') or []:
                kind = need.get('kind') if isinstance(need, dict) else None
                if not isinstance(kind, str) or kind not in KINDS: continue
                if kind == 'approve' and need.get('held') is True: continue      # THONGNHAT: the last revision is not reviewed yet
                revision, milestone = need.get('revision'), (need.get('milestone') if kind == 'owner_try' else None)
                detail = need.get('source') if kind == 'stopped' else milestone or need.get('id') or need.get('request_id')
                # A silence is keyed by who (session, sub-agent) and which turn (the time of its last line), never by the minutes it has lasted: one ring each.
                if kind == 'worker_silent': detail = [need.get('session'), need.get('agent'), need.get('last_at')]
                key = hashlib.sha256(json.dumps([root, task.get('id'), kind, revision, detail], ensure_ascii=False, default=str).encode('utf-8')).hexdigest()[:32]
                if key in seen: continue
                seen.add(key)
                since = (need.get('asked_at') if kind in ('request', 'worker_silent') else None) or _at(task)
                steps = (need.get('steps') or (task.get('owner_view') or {}).get('acceptance_steps')) if kind in ('accept', 'owner_try') else None
                from . import slack_thread
                blocked = slack_thread.blocked_for(state_root, task.get('plan') or task.get('id'))
                found.append({'key': key, 'blocked': blocked, 'name': slack_filter.plain_name(task, blocked), 'steps': steps, 'kind': kind, 'task_id': task.get('id'), 'number': number, 'plan': task.get('plan'), 'title': task.get('headline') or task.get('title'),
                              'revision': revision, 'milestone': milestone, 'since': since})
    return sorted(found, key=lambda item: (str(item['task_id']), item['kind']))


def messages(state_root, config):
    """The strings to send now, one dict per need: {'key', 'dm', 'channel'}. Only filtered strings; no text of the owner's work is passed raw."""
    user = config.get('user') if isinstance(config, dict) else None
    out = []
    for item in needs(state_root):
        dm = slack_filter.bell_line(item['kind'], item['title'], item.get('plan'), item['since'])
        mention = isinstance(user, str) and slack_config.USER.fullmatch(user) is not None
        one = {'key': item['key'], 'dm': dm, 'channel': slack_filter.channel_line(user, dm) if mention else dm}
        if mention and config.get('threads'): one.update(reminder=slack_filter.reminder(user, item, config.get('replies')), item=item)
        out.append(one)
    return out


def delete_task(state_root, runner=None):
    """Delete the scheduled task 'OneCrew Slack bell'. True when it is gone: deleted now, or the list of all tasks was read and does not hold it.
    False when the delete failed and the list could not be read or still holds the task (an error of the second command is never taken as 'gone')."""
    run = runner if runner is not None else subprocess.run
    name = task_name(state_root)

    def schtasks(*words, **more):
        return run(['schtasks', *words], capture_output=True, creationflags=NO_WINDOW, **more)
    try:
        if schtasks('/Delete', '/TN', name, '/F').returncode == 0: return True
        listing = schtasks('/Query', '/FO', 'CSV', '/NH', text=True, errors='replace')
        if listing.returncode != 0: return False
        shown = getattr(listing, 'stdout', None)
        return isinstance(shown, str) and name.lower() not in shown.lower()
    except (OSError, subprocess.SubprocessError):
        raise LedgerError(NOT_RUN) from None


def new_table():
    return {'version': SENT_VERSION, 'summary': 'none', 'last_run': None, 'entries': {}}


def load_table(state_root):
    '''The sent table, or a new one when there is no file. A file that cannot be read stops with a fixed text and is never rebuilt: a new table would send everything again.'''
    path = slack_config.sent_path(state_root)
    try:
        raw = path.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        return new_table()
    except (OSError, ValueError):
        raise LedgerError(BAD_TABLE) from None
    try:
        table = json.loads(raw)
        entries, last_run = table['entries'], table.get('last_run')
        if table.get('version') != SENT_VERSION or table.get('summary') not in SUMMARIES or not isinstance(entries, dict): raise ValueError()
        if last_run is not None: datetime.datetime.fromisoformat(last_run)           # a text that is not a time is refused (it would be printed by status)
        if not all(isinstance(entry, dict) and entry.get('state') in STATES for entry in entries.values()): raise ValueError()
        if table['summary'] == 'none' and entries: raise ValueError()               # a first run never happened, yet things were sent: not a table this code wrote
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise LedgerError(BAD_TABLE) from None
    return table


def save_table(state_root, table):
    '''Write the table through a temporary file in the same folder renamed over it; the folder is made when missing.'''
    path = slack_config.sent_path(state_root)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(table, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, path)
    except OSError:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise LedgerError(NOT_SAVED) from None


def _stamp(now):
    if isinstance(now, str): return now
    return (now if now is not None else datetime.datetime.now().astimezone()).isoformat(timespec='seconds')


def _entry(state, kind, stamp, code=None):
    entry = {'state': state, 'kind': kind, 'at': stamp}
    if code: entry['code'] = code
    return entry


def _code(error):
    '''The fixed Slack code in the error text, only when it is one of slack_send.CODES.'''
    found = CODE_IN_TEXT.search(str(error))
    return found.group(1) if found and found.group(1) in slack_send.CODES else None


def _failure(error):
    return ('unknown', None) if error.unknown_outcome else ('retry', _code(error))


class _Sender:
    '''One private message and one channel message per need; the private channel is opened once per run.'''

    def __init__(self, client, config):
        self.client, self.config, self.dm, self.channel_skipped = client, config, None, False

    def send_channel(self, channel_text):
        '''(state, code, wait) for the channel message alone: partial means a 429 refused it again, so it is still to send.'''
        try:
            slack_send.post(self.client, self.config['channel'], channel_text)
        except slack_send.RateLimited as error:
            return 'partial', None, error.retry_after
        except slack_send.SendError as error:
            if error.unknown_outcome: return 'unknown', None, None
            return 'partial', _code(error), None
        return 'sent', None, None

    def send_need(self, current, still):
        return self.send(current['dm'], current['channel'], still)

    def send(self, dm_text, channel_text, still=None):
        '''(state, code, wait): sent, unknown and failed are final and the need is never sent again; retry means no message reached Slack (wait: seconds Slack asked for, or None);
        partial: the private message is out and a 429 refused the channel one; dropped: still() said the need is gone before anything was sent.
        channel_text None sends the private message alone (the first-run summary). still() is asked right before the private message and again right before the channel one;
        when the need went away in between, the private message stays sent and self.channel_skipped says the channel one was not.
        dm_text may be a function: it is called after the private channel is open, right before the message, and returns the text or None (nothing left to say: dropped).'''
        self.channel_skipped = False
        if self.dm is None:
            try:
                self.dm = slack_send.open_dm(self.client, self.config['user'])
            except slack_send.RateLimited as error:
                return 'retry', None, error.retry_after
            except slack_send.SendError as error:
                return 'retry', _code(error), None
        if still is not None and not still(): return 'dropped', None, None
        if callable(dm_text): dm_text = dm_text()
        if dm_text is None: return 'dropped', None, None
        try:
            slack_send.post(self.client, self.dm, dm_text)
        except slack_send.RateLimited as error:
            return 'retry', None, error.retry_after
        except slack_send.SendError as error:
            return (*_failure(error), None)
        if channel_text is None: return 'sent', None, None
        if still is not None and not still():
            self.channel_skipped = True
            return 'sent', None, None
        return self.send_channel(channel_text)


def _remind_path(state_root):
    return slack_config.sent_path(state_root).with_name('remind.json')


def _load_reminders(state_root):
    try:
        value = json.loads(_remind_path(state_root).read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}       # any other read error is raised: a table that was not read is never written over


def _save_reminders(state_root, table):
    path = _remind_path(state_root)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(table, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, path)
    except OSError:
        raise LedgerError(NOT_SAVED) from None


class _ThreadSender(_Sender):
    """Threads on: a need rings ONCE, in the task's thread; a private message only when the thread cannot take it."""

    def __init__(self, client, config, state_root, now):
        super().__init__(client, config)
        self.state_root, self.now = state_root, now
        self.channel = config.get('threads_channel') or config['channel']

    def send_need(self, current, still):
        item = current.get('item')
        if item is None: return self.send(current['dm'], current['channel'], still)
        from . import slack_sync
        self.channel_skipped = False
        for _ in (1, 2):                    # a second turn only after the thread's head was found gone
            try:
                head = slack_sync.thread(self.state_root, self.client, self.channel, item['task_id'], self.now)
            except Exception as error:   # noqa: BLE001 - Slack's rate limit: next run; a refusal or a file of this machine: private message
                if isinstance(error, slack_send.SendError) and slack_sync.temporary(error): return 'retry', None, getattr(error, 'retry_after', None)
                break
            if head is None: break   # refused, or the head is unknown: one private message
            if not still(): return 'dropped', None, None
            mark = {'task': item['task_id'], 'kind': item['kind'], 'revision': item['revision'], 'name': item['name'], 'channel': self.channel}
            try:                # the place is taken first: a reminder that cannot be recorded could never be edited
                table = _load_reminders(self.state_root)
                table[current['key']] = mark
                _save_reminders(self.state_root, table)
            except (LedgerError, OSError):
                break               # a table that cannot be opened or written is left as it is
            # One ring: _run saved this need as 'sending' before this call and never sends a key it holds again, so a run that dies after this post
            # stays silent next time. Every 'retry' here or above means the reminder has not reached Slack.
            try:
                ts = slack_send.post(self.client, self.channel, current['reminder'], thread_ts=head, username=slack_sync.PM[0], icon_emoji=slack_sync.PM[1])
            except slack_send.RateLimited as error:
                return 'retry', None, error.retry_after
            except slack_send.SendError as error:
                if error.unknown_outcome: return 'unknown', None, None
                if slack_sync.temporary(error): return 'retry', None, None
                if any(code in str(error) for code in slack_sync.GONE):
                    try:
                        slack_sync.forget(self.state_root, item['task_id'])
                    except OSError:
                        break
                    continue
                break
            mark['ts'] = ts
            try:
                _save_reminders(self.state_root, table)
            except LedgerError:
                pass            # the reminder is out; only its later edit is lost
            return 'sent', None, None
        return self.send(current['dm'], None, still)


def _settle(state_root, client):
    """Every reminder whose need is gone is edited in place: replaced by a newer revision, or done. Returns how many were edited."""
    from . import tracking
    try:
        table, edited = _load_reminders(state_root), 0
    except OSError:
        return 0
    if not table: return 0
    live = {item['key'] for item in needs(state_root)}
    tasks = {t.get('id'): t for p in tracking.overview(state_root, comparison=False).get('projects') or [] for t in p.get('tasks') or []}
    for key, one in list(table.items()):
        if key in live: continue
        if 'ts' not in one:     # a place taken for a reminder that never went out, or whose ts was not saved
            del table[key]
            _save_reminders(state_root, table)
            continue
        task = tasks.get(one.get('task'))
        if not task or task.get('root_status') == 'unknown': continue
        revision, latest = one.get('revision'), task.get('contract_revision')
        newer = one.get('kind') in ('approve', 'accept', 'owner_try') and isinstance(latest, int) and isinstance(revision, int) and latest > revision
        if not newer and any(n.get('kind') == 'approve' and n.get('held') and n.get('revision') == revision for n in task.get('needs_user') or []): continue
        doing = slack_filter.doing(one['kind'], revision)
        text = f"Đã thay bằng bản {latest}: không cần {doing} nữa · {one['name']}" if newer else f"Đã xong, không còn chờ bạn: {doing} · {one['name']}"
        try:
            slack_send.update(client, one['channel'], one['ts'], text)
            edited += 1
        except slack_send.RateLimited:
            break
        except slack_send.SendError as error:
            if error.unknown_outcome or not any(code in str(error) for code in ('message_not_found', 'cant_update_message', 'edit_window_closed', 'invalid_ts')): continue
        del table[key]
        _save_reminders(state_root, table)
    return edited


def _result():
    return {'sent': 0, 'summary': False, 'dropped': 0, 'unknown': 0, 'failed': 0, 'rate_limited': False}


def _first(state_root, sender, config, table, found, stamp):
    '''The first run: every need that exists now is marked seeded and ONE private message (the summary) goes out instead of one message per old need.'''
    before = dict(table['entries'])
    for item in found: table['entries'][item['key']] = _entry('seeded', item['kind'], stamp)
    table['summary'] = 'sending'
    save_table(state_root, table)                       # saved before Slack is called: a run that dies now never sends the summary again
    def text():
        waiting = len(needs(state_root))                # counted again after the private channel is open, right before the message
        return slack_filter.summary(waiting) if waiting else None
    state, code, wait = sender.send(text, None)
    if code and state in ('retry', 'partial'): table['last_refusal'] = code
    if state == 'retry': table['entries'], table['summary'] = before, 'none'
    else: table['summary'] = state
    save_table(state_root, table)
    if wait is not None: return {'rate_limited': True, 'retry_after': wait}
    result = _result()
    result['summary'] = state == 'sent'
    if state in ('unknown', 'failed'): result[state] = 1
    return result


class _RunLock:
    '''An operating-system lock on one byte of run.lock, held for the whole run: a run that is still alive is never overtaken, and a dead one frees it.'''

    def __init__(self, path):
        self.path, self.fd = path, None

    def take(self):
        import msvcrt
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(self.path), os.O_CREAT | os.O_RDWR)
        except OSError:
            raise LedgerError(NOT_LOCKED) from None
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError:
            os.close(fd)
            return False
        self.fd = fd
        return True

    def release(self):
        import msvcrt
        if self.fd is None: return
        try:
            os.lseek(self.fd, 0, 0)
            msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        os.close(self.fd)
        self.fd = None


def _deliver(entries, key, kind, stamp, state, code, result):
    '''Record what a send ended with; True when the run goes on (nothing was refused by a 429).'''
    if state == 'retry': entries.pop(key, None)
    else: entries[key] = _entry(state, kind, stamp, code)
    if state in ('sent', 'unknown', 'failed', 'dropped'): result[state] += 1
    return state not in ('retry', 'partial')


def _finish_partial(state_root, sender, config, entries, table, stamp, result):
    '''Entries whose private message went out but whose channel message a 429 refused: send the channel message alone, once. None when the run goes on.'''
    for key, entry in list(entries.items()):
        if entry['state'] != 'partial': continue
        current = {message['key']: message for message in messages(state_root, config)}.get(key)
        if current is None:
            entries[key] = _entry('sent', entry.get('kind'), stamp)       # the private message is out and the need is gone: nothing more to say
            result['channel_dropped'] = result.get('channel_dropped', 0) + 1
            save_table(state_root, table)
            continue
        entries[key] = _entry('sending', entry.get('kind'), stamp)
        save_table(state_root, table)                                       # claimed before Slack is called
        current = {message['key']: message for message in messages(state_root, config)}.get(key)       # read again right before the channel message
        if current is None:
            entries[key] = _entry('sent', entry.get('kind'), stamp)
            result['channel_dropped'] = result.get('channel_dropped', 0) + 1
            save_table(state_root, table)
            continue
        state, code, wait = sender.send_channel(current['channel'])
        goes_on = _deliver(entries, key, entry.get('kind'), stamp, state, code, result)
        if code and state in ('retry', 'partial'): table['last_refusal'] = code
        save_table(state_root, table)
        if wait is not None: return {'rate_limited': True, 'retry_after': wait}
        if not goes_on: return result
    return None


def _run(state_root, sender, config, stamp, limit):
    table = load_table(state_root)
    table['last_run'] = stamp
    entries = table['entries']
    if table['summary'] == 'none':
        found = needs(state_root)
        if found: return _first(state_root, sender, config, table, found, stamp)
        table['summary'] = 'skipped'
        save_table(state_root, table)
        return _result()
    for key, entry in list(entries.items()):
        if isinstance(entry, dict) and entry.get('state') == 'failed': entries.pop(key, None)
    result, handled = _result(), 0
    stopped = _finish_partial(state_root, sender, config, entries, table, stamp, result)
    if stopped: return stopped
    for item in needs(state_root):
        key = item['key']
        if key in entries: continue
        if handled >= limit: break
        handled += 1
        current = {message['key']: message for message in messages(state_root, config)}.get(key)       # looked at again just before sending
        if current is None:
            entries[key] = _entry('dropped', item['kind'], stamp)
            result['dropped'] += 1
            save_table(state_root, table)
            continue
        entries[key] = _entry('sending', item['kind'], stamp)
        save_table(state_root, table)                   # claimed before Slack is called: a run that dies now never sends this need again
        def still(key=key):
            return key in {message['key'] for message in messages(state_root, config)}      # read again right before each message

        state, code, wait = sender.send_need(current, still)
        if sender.channel_skipped: result['channel_dropped'] = result.get('channel_dropped', 0) + 1       # the key shows up only when it happened
        goes_on = _deliver(entries, key, item['kind'], stamp, state, code, result)
        if code and state in ('retry', 'partial'): table['last_refusal'] = code
        save_table(state_root, table)
        if wait is not None: return {'rate_limited': True, 'retry_after': wait}
        if not goes_on: break
    save_table(state_root, table)
    return result


def _threads(state_root, client, config, now):
    '''The thread sync after the bell: the counts of slack_sync.sync, or {'stopped': True, 'error': <error type>} when it stopped (the lines go again next run). The ledger is only read.'''
    from . import slack_sync
    try:
        return slack_sync.sync(state_root, client, config.get('threads_channel') or config['channel'], slack_sync.jobs(state_root, now), now=now, reminded=True)
    except Exception as error:                      # noqa: BLE001 - the bell is done: only the kind of the error is kept, never its text
        return {'stopped': True, 'error': type(error).__name__}


def _board(state_root, client, config, now):
    '''The one pinned board message of the main channel, edited in place. Kept in board.json beside sent.json; an error never stops the run (the bell is done).'''
    from . import slack_board, slack_sync, tracking
    path = slack_config.sent_path(state_root).with_name('board.json')
    try:
        state = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(state, dict): raise ValueError()
    except FileNotFoundError:
        state = {}
    except (OSError, ValueError) as error:      # a board that cannot be read is left alone: as empty it would post a second one
        return {'stopped': True, 'error': type(error).__name__}

    def save():
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(state), encoding='utf-8')
        os.replace(temporary, path)                 # a torn file would read as empty and post a second board
    try:
        stamp, threads = _stamp(now), slack_sync._load(state_root)
        channel = config.get('threads_channel') or config['channel']

        def link(task_id):
            entry = threads.get(task_id) or {}
            return slack_board.thread_link(entry.get('channel', channel), entry['ts']) if entry.get('head') == 'sent' and entry.get('ts') else None
        from . import slack_thread

        def blocked(task): return slack_thread.blocked_for(state_root, task.get('plan') or task.get('id'))
        text = slack_board.board(slack_board.tasks_from_overview(tracking.overview(state_root, comparison=False), stamp, link, blocked), stamp)
        slack_board.sync_board(state, client, config['channel'], text, save)
    except Exception as error:                      # noqa: BLE001 - only the kind of the error is kept, never its text
        return {'stopped': True, 'error': type(error).__name__}
    finally:
        try:
            save()
        except OSError:
            pass
    return {'pin': state.get('pin')}


def _replies(state_root, client, config, now):
    '''What the owner typed in the threads, last in the run: an error never stops the bell, the threads or the board.'''
    from . import slack_inbox
    try:
        return slack_inbox.poll(state_root, client, config, now)
    except Exception as error:                      # noqa: BLE001 - only the kind of the error is kept, never its text
        return {'stopped': True, 'error': type(error).__name__}


def run_once(state_root, client, now=None, limit=10):
    '''One run of the scheduled task: the counts, {'skipped': 'busy'}, or {'rate_limited': True, 'retry_after': seconds}.'''
    lock = _RunLock(slack_config.sent_path(state_root).with_name(LOCK))
    if not lock.take(): return {'skipped': 'busy'}
    try:
        config = slack_config.load(state_root)
        if config is None: raise LedgerError(NO_CONFIG)
        sender = _ThreadSender(client, config, state_root, now) if config.get('threads') else _Sender(client, config)
        result = _run(state_root, sender, config, _stamp(now), limit)  # the bell first
        if config.get('threads') and not result.get('rate_limited'):
            try:
                result['settled'] = _settle(state_root, client)
            except Exception as error:          # noqa: BLE001 - only the kind of the error is kept
                result['settled'] = type(error).__name__
            result['threads'] = _threads(state_root, client, config, now)
            result['board'] = _board(state_root, client, config, now)
            if config.get('replies'): result['replies'] = _replies(state_root, client, config, now)
        return result
    finally:
        lock.release()


def task_command(state_root, python=None):
    '''The command line of the scheduled task: pythonw.exe beside the interpreter (no console window), no secret. Without pythonw.exe there is no command: a task
    that would open a console window every minute is not created.'''
    base = str(python) if python is not None else sys.executable
    windowless = os.path.join(os.path.dirname(base), 'pythonw.exe')
    quote = chr(34)
    if not os.path.isfile(windowless): raise LedgerError(NO_WINDOWLESS)
    chosen = windowless
    return quote + chosen + quote + ' -m onecrew.v2.slack_cli --state-root ' + quote + os.path.abspath(str(state_root)) + quote + ' run'


def task_name(state_root):
    return TASK_NAME + ' ' + slack_config.base_dir(state_root).name


def _drop_legacy(state_root, run):
    try:
        done = run(['schtasks', '/Query', '/TN', TASK_NAME, '/XML'], capture_output=True, text=True, creationflags=NO_WINDOW)
        if done.returncode != 0: return
        root = ElementTree.fromstring((done.stdout or '').strip())
        parts = []
        for element in root.iter():
            name = element.tag.rsplit('}', 1)[-1] if isinstance(element.tag, str) else ''
            if name == 'Arguments': parts.append(element.text or '')
        tokens = []
        for token in shlex.split(' '.join(parts), posix=False):
            if len(token) >= 2 and token.startswith(chr(34)) and token.endswith(chr(34)): token = token[1:-1]
            tokens.append(token)
        hits = [at for at, token in enumerate(tokens) if token == '--state-root']
        if len(hits) != 1 or hits[0] + 1 >= len(tokens): return
        if os.path.normcase(os.path.abspath(tokens[hits[0] + 1])) != os.path.normcase(os.path.abspath(str(state_root))): return
        run(['schtasks', '/Delete', '/TN', TASK_NAME, '/F'], capture_output=True, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError, ElementTree.ParseError, ValueError):
        return


def create_task(state_root, runner=None, python=None):
    '''Create or replace the task that runs every minute under the current account: no user, no password, no environment variable.'''
    run = runner if runner is not None else subprocess.run
    words = ['schtasks', '/Create', '/TN', task_name(state_root), '/SC', 'MINUTE', '/MO', '1', '/TR', task_command(state_root, python), '/F']
    try:
        done = run(words, creationflags=NO_WINDOW, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        raise LedgerError(NOT_CREATED) from None
    if done.returncode != 0: raise LedgerError(NOT_CREATED)
    _drop_legacy(state_root, run)


def _same(left, right):
    def plain(text):
        return ' '.join(text.replace(chr(34), '').split()).casefold()
    return plain(left) == plain(right)


def task_state(state_root, runner=None, python=None):
    '''missing: no task; stale: it runs another command than task_command gives now (run slack on again); present: the same, or not decidable.'''
    run = runner if runner is not None else subprocess.run
    try:
        done = run(['schtasks', '/Query', '/TN', task_name(state_root), '/XML'], capture_output=True, text=True)
    except (OSError, subprocess.SubprocessError):
        return 'missing'
    if done.returncode != 0: return 'missing'
    try:
        root = ElementTree.fromstring((done.stdout or '').strip())
        words = {}
        for element in root.iter():
            name = element.tag.rsplit('}', 1)[-1] if isinstance(element.tag, str) else ''
            if name in ('Command', 'Arguments') and name not in words: words[name] = element.text or ''
    except (ElementTree.ParseError, ValueError, TypeError, AttributeError):
        return 'present'
    if 'Command' not in words: return 'present'
    try:
        expected = task_command(state_root, python)
    except LedgerError:
        return 'present'
    return 'present' if _same(words['Command'] + ' ' + words.get('Arguments', ''), expected) else 'stale'


def _board_file(state_root):
    path = slack_config.sent_path(state_root).with_name('board.json')
    try:
        state = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return path, {}
    return path, state if isinstance(state, dict) else {}


def board_stuck(state_root):
    """True when the post of the summary message may or may not have arrived twice in a row: it is not posted again by itself."""
    state = _board_file(state_root)[1]
    return bool(state.get('posting') and state.get('again'))


def board_retry(state_root):
    """The owner set the channel again: the summary message is owed once more (it may then show twice)."""
    path, state = _board_file(state_root)
    if not (state.pop('posting', None) or state.pop('again', None)): return
    state.pop('again', None)
    path.write_text(json.dumps(state), encoding='utf-8')


def status(state_root, runner=None, python=None):
    '''What the bell is doing: no token read, no network.'''
    table = load_table(state_root)
    entries = table['entries']

    def count(*states):
        return sum(1 for entry in entries.values() if entry['state'] in states)
    out = {'configured': slack_config.load(state_root) is not None, 'task': task_state(state_root, runner, python), 'last_run': table['last_run'],
            'sent': count('sent'), 'unknown': count('unknown', 'sending') + (1 if table['summary'] in ('unknown', 'sending') else 0),
            'failed': count('failed') + (1 if table['summary'] == 'failed' else 0),
            'waiting': count('partial') + sum(1 for need in needs(state_root) if need['key'] not in entries)}
    out['last_refusal'] = table.get('last_refusal')
    if board_stuck(state_root):
        out['board'] = 'Chưa rõ tin tổng đã đăng chưa nên không tự đăng nữa: xem kênh, nếu không thấy thì chạy lại onecrew slack setup --channel … --user …'
    from . import slack_sync
    out['threads'] = dict(on=(slack_config.load(state_root) or {}).get('threads') is True, **slack_sync.counts(state_root))
    if (slack_config.load(state_root) or {}).get('replies'):
        from . import slack_inbox
        out['replies'] = dict(on=True, **slack_inbox.counts(state_root))
    from . import slack_inbox
    if slack_inbox.extra(state_root): out['reply_folder'] = slack_inbox.extra(state_root)
    return out
