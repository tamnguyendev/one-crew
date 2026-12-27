"""THEODOI46 P3: tokens and dollars per task, read from hook.usage events (the last row of each session is its total). Read-only.

What the numbers are not: only the main log of a session is read (no helpers, no Codex/Kiro turns); a session that worked on several tasks
cannot be split, so it is given to none of them and listed once as shared; a row with no tokens says the log had grown too large to read, so
the earlier number is old."""
import json

from . import cost_report, namespaces, report
from .diagnostics import redact_line

KEYS = ('input', 'output', 'cache_write', 'cache_read')
NO_NUMBER = 'chưa có số'       # the row of a task that has no hook.usage yet
SHARED_NUMBER = 'dùng chung phiên với việc khác, không chia được'
TOO_LARGE = 'nhật ký phiên quá lớn hay đọc quá chậm, không đọc được số'


def _zero():
    return dict.fromkeys(KEYS, 0)


def _usd(tokens, price):
    if not price: return None                  # an unpriced model is said so, never counted as free
    return cost_report.usd({'in': tokens['input'], 'out': tokens['output'], 'cache_read': tokens['cache_read'],
                            'cache_write_5m': tokens['cache_write'], 'cache_write_1h': 0}, price)


def _sum(tokens):
    return dict(tokens, total=sum(tokens[k] for k in KEYS))


def has_numbers(state_root):
    """Does the ledger hold any hook.usage? False when it cannot be read: the page then stays as it was."""
    try:
        with report._Reader(state_root).transaction() as conn:
            return bool(conn and conn.execute("SELECT 1 FROM events WHERE kind='hook.usage' LIMIT 1").fetchone())
    except Exception:                                  # noqa: BLE001 - the page is served either way
        return False


def view(state_root, plan=None, project=None):
    table, source, _ = cost_report.read_prices(state_root)
    reader = report._Reader(state_root)
    found = []                # (task id, project id, name, {session: newest total of this task's rows, or None}) of every task: sharing is
    titles = {}
    totals, stale, owners = {}, {}, {}          # seen only over all of them. totals: newest numbers of a session; stale: its newest row has none
    with reader.transaction() as conn:
        rows = conn.execute('SELECT id, project_id, request_key FROM tasks ORDER BY created_at, id').fetchall() if conn else []
        for row in rows:
            if not row['request_key'].startswith((namespaces.LEGACY, namespaces.NAMESPACED)): continue
            name = namespaces.parse(row['request_key'])[0]
            last = conn.execute("SELECT payload FROM events WHERE task_id=? AND kind IN ('plan.proposed','plan.amended') ORDER BY seq DESC LIMIT 1", (row['id'],)).fetchone()
            title = json.loads(last['payload']).get('title') if last else None
            if isinstance(title, str) and title:
                title = redact_line(' '.join(title.split()))[0]
                titles[row['id']] = title[:90] + ('…' if len(title) > 90 else '')
            keys = []
            for r in conn.execute("SELECT seq, payload FROM events WHERE task_id=? AND kind='hook.usage' ORDER BY seq", (row['id'],)):
                p = json.loads(r['payload'])
                numbers = isinstance(p.get('tokens'), dict)
                if not numbers and p.get('tokens') is not None: continue
                key = p.get('session') or (row['id'],)          # a row without a session name is never merged with another task's
                if key not in keys: keys.append(key)
                if numbers and (key not in totals or r['seq'] > totals[key][0]): totals[key] = (r['seq'], p)
                if key not in stale or r['seq'] > stale[key][0]: stale[key] = (r['seq'], not numbers)
            for key in keys:
                names = owners.setdefault(key, {})
                names[row['id']] = name
            found.append((row['id'], row['project_id'], name, keys))
    tasks, groups, counted = [], {}, {}
    for task_id, project_id, name, keys in found:
        if (plan and name != plan) or (project and project_id != project): continue
        own = [k for k in keys if len(owners[k]) == 1]
        shared = sorted({n for k in keys for t, n in owners[k].items() if t != task_id})
        old = any(stale[k][1] for k in own)
        for k in keys:
            if k in totals: counted[k] = totals[k][1]
            if len(owners[k]) > 1: groups.setdefault(tuple(sorted(owners[k].values())), {})[k] = None
        numbered = [totals[k][1] for k in own if k in totals]
        entry = {'plan': name, 'title': titles.get(task_id), 'tokens': None, 'usd': None, 'models': [], 'roles': [], 'shared': shared, 'stale': old}
        if numbered:
            whole, by_model, usd, unpriced = _priced(numbered, table)
            entry.update(tokens=_sum(whole), usd=usd, models=by_model, unpriced=unpriced)
        else:
            entry['note'] = SHARED_NUMBER if shared else TOO_LARGE if old else NO_NUMBER
        tasks.append(entry)
    together = []
    for names, keys in sorted(groups.items()):
        numbered = [totals[k][1] for k in keys if k in totals]
        whole, by_model, usd, unpriced = _priced(numbered, table)
        together.append({'plans': list(names), 'tokens': _sum(whole) if numbered else None, 'usd': usd if numbered else None,
                         'models': by_model, 'unpriced': unpriced, 'stale': any(stale[k][1] for k in keys)})
    _, _, total, unpriced = _priced(list(counted.values()), table)
    return {'tasks': tasks, 'shared': together, 'total_usd': total, 'total_unpriced': unpriced, 'prices_source': source}


def _priced(rows, table):
    """(tokens, rows by model, dollars, models without a price) of session totals. Dollars leave the unpriced models out, and are None
    (never 0) when not one model has a price."""
    whole, models = _zero(), {}
    for p in rows:
        t = {k: p['tokens'][k] if type(p['tokens'].get(k)) is int else 0 for k in KEYS}
        m = models.setdefault(p.get('model') or '?', _zero())
        for k in KEYS: whole[k] += t[k]; m[k] += t[k]
    by_model = [{'model': n, 'tokens': _sum(t), 'usd': _usd(t, cost_report.price_of(table, n))} for n, t in sorted(models.items())]
    unpriced = [m['model'] for m in by_model if m['usd'] is None]
    usd = None if unpriced and len(unpriced) == len(by_model) else sum((m['usd'] or 0.0 for m in by_model), 0.0)
    return whole, by_model, usd, unpriced
