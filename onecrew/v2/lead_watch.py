"""LEADDIEUPHOI: count what the lead (a call without agent_id) does itself instead of handing to a role. Pure: no I/O except the owner's switch file."""
import json
import posixpath
import re
from pathlib import Path

MARK = '[lead-dieu-phoi]'
CONFIG = 'lead-chi-dieu-phoi.json'
EDITS = ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')
NO_DIFF = ('--stat', '--name-only', '--name-status', '--shortstat', '--numstat', '--check', '--quiet', '-q')


def _segments(cmd):
    return [s.strip() for s in re.split(r'&&|\|\||;|\||\n', cmd) if s.strip()]


def _prog(words):
    return posixpath.basename(words[0].replace('\\', '/')).casefold().removesuffix('.exe') if words else ''


def classify(event, root):
    """Lead branch (D9/I5b): 'edit' | 'diff' | 'test' | None for a call WITHOUT agent_id (the lead's own). A call with agent_id (a helper) is always None."""
    if event.get('agent_id'):
        return None
    tool, ti = event.get('tool_name'), event.get('tool_input')
    if not isinstance(ti, dict):
        return None
    if tool in EDITS:
        low = str(ti.get('file_path') or ti.get('notebook_path') or '').replace('\\', '/').casefold()
        return None if low.endswith(('.md', '.txt')) or '/.onecrew/' in low else 'edit'
    if tool in ('Bash', 'PowerShell'):
        for seg in _segments(str(ti.get('command') or '')):
            words = seg.split()
            if _prog(words) == 'onecrew':
                continue
            if re.search(r'(^|\s)git(\s+-C\s+\S+)?\s+(diff|show)\b', seg) or re.search(r'\bgit\s+log\b.*(\s-p\b|--patch)', seg):
                if not any(f in words for f in NO_DIFF):
                    return 'diff'
            elif re.search(r'-m\s+(unittest|pytest)\b', seg) or _prog(words) == 'pytest':
                return 'test'
    return None


def due(count, limit=2):
    """count is the number after this call: first reminder past the limit, then every 5th."""
    return count > limit and (count - limit - 1) % 5 == 0


def _config(state_root):
    try:
        value = json.loads((Path(state_root) / 'plans' / CONFIG).read_text(encoding='utf-8-sig'))
    except Exception:
        return {}
    return value if isinstance(value, dict) else {}


def blocking(state_root):
    return _config(state_root).get('block') is True


def limit(state_root):
    value = _config(state_root).get('limit')
    return value if type(value) is int and value >= 0 else 2


def helper_violation(event):
    """Helper branch (D9/I5b): 'contract' only when a call WITH agent_id (a helper role) runs onecrew plan propose|amend|respond.
    A call without agent_id (the lead) is None here: the lead is counted by classify(), never by this function. A helper's edit/diff/test is not counted anywhere."""
    if not event.get('agent_id'):
        return None
    ti = event.get('tool_input')
    if event.get('tool_name') not in ('Bash', 'PowerShell') or not isinstance(ti, dict):
        return None
    for seg in _segments(str(ti.get('command') or '')):
        words = seg.split()
        if _prog(words) == 'onecrew' and 'plan' in words:
            i = words.index('plan')
            if i + 1 < len(words) and words[i + 1] in ('propose', 'amend', 'respond'):
                return 'contract'
    return None


def applies(plan):
    """The governing plan lets edits, names roles, and the state has owner-rules.md; any error means no."""
    try:
        from ..ledger import Ledger
        from . import contract as contracts
        if not (Path(plan.get('state_root') or '.') / 'plans' / 'owner-rules.md').is_file():
            return False
        ledger = Ledger(Path(plan['project']), Path(plan['state_root']))
        c = contracts.read_revision(ledger, plan['anchor'], plan['revision'], plan.get('plan_sha'))[0]
        if not ((c.get('authority') or {}).get('edit') is True and (c.get('scope') or {}).get('owned')):
            return False
        return bool((c.get('assignment') or {}).get('roles'))
    except Exception:
        return False
