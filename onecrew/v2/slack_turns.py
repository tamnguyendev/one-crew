"""slack_turns (phase 1): which things wait for the owner, the message strings built from them, and removing the scheduled task.

Reads the ledger only through tracking.overview; writes nothing. Phase 2 adds the send loop."""
import hashlib
import json
import subprocess

from . import slack_config, slack_filter
from ..ledger import LedgerError

TASK_NAME = 'OneCrew Slack bell'
KINDS = frozenset({'request', 'approve', 'stopped', 'accept', 'owner_try'})
NO_WINDOW = 0x08000000      # CREATE_NO_WINDOW
NOT_RUN = 'Không chạy được schtasks để xoá tác vụ hẹn giờ Slack'


def _at(task):
    update = task.get('last_update')
    return update.get('at') if isinstance(update, dict) else None


def needs(state_root, now=None):
    """What waits for the owner now: one dict per need (key, kind, task_id, number, title, revision, milestone, since), sorted by (task_id, kind)."""
    from . import tracking
    overview = tracking.overview(state_root, comparison=False)
    found, seen, number = [], set(), 0
    for project in overview.get('projects') or []:
        for task in project.get('tasks') or []:
            number += 1
            for need in task.get('needs_user') or []:
                kind = need.get('kind') if isinstance(need, dict) else None
                if not isinstance(kind, str) or kind not in KINDS: continue
                revision, milestone = need.get('revision'), (need.get('milestone') if kind == 'owner_try' else None)
                detail = milestone or need.get('id') or need.get('request_id')
                key = hashlib.sha256(json.dumps([str(state_root), task.get('id'), kind, revision, detail], ensure_ascii=False, default=str).encode('utf-8')).hexdigest()[:32]
                if key in seen: continue
                seen.add(key)
                since = (need.get('asked_at') if kind == 'request' else None) or _at(task)
                found.append({'key': key, 'kind': kind, 'task_id': task.get('id'), 'number': number, 'title': task.get('headline') or task.get('title'),
                              'revision': revision, 'milestone': milestone, 'since': since})
    return sorted(found, key=lambda item: (str(item['task_id']), item['kind']))


def messages(state_root, config):
    """The strings to send now, one dict per need: {'key', 'dm', 'channel'}. Only filtered strings; no text of the owner's work is passed raw."""
    user = config.get('user') if isinstance(config, dict) else None
    out = []
    for item in needs(state_root):
        dm = slack_filter.line(item['kind'], slack_filter.task_name(item['title'], item['number']), item['revision'], item['milestone'], item['since'])
        mention = isinstance(user, str) and slack_config.USER.fullmatch(user) is not None
        out.append({'key': item['key'], 'dm': dm, 'channel': slack_filter.channel_line(user, dm) if mention else dm})
    return out


def delete_task(runner=None):
    """Delete the scheduled task 'OneCrew Slack bell'. True when it is gone: deleted now, or there was none."""
    run = runner if runner is not None else subprocess.run

    def schtasks(*words):
        return run(['schtasks', *words], capture_output=True, creationflags=NO_WINDOW).returncode
    try:
        if schtasks('/Delete', '/TN', TASK_NAME, '/F') == 0: return True
        return schtasks('/Query', '/TN', TASK_NAME) != 0       # still listed: it could not be deleted; not listed: there was none
    except (OSError, subprocess.SubprocessError):
        raise LedgerError(NOT_RUN) from None
