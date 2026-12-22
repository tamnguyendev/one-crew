"""MOHINH45B (D1, D2): what one model has shown it can answer, as a pure function of the rows of the ledger; no table of its own.

`learn(rows, declared)` folds the return rows of engine_role ({'status', 'lines'}, oldest first) into a profile: the line limit to ask the model for
(starts at 150; a cut or an over-long answer lowers it to 3/5 of the shorter of the limit and the lines seen; three good answers in a row raise it by
a quarter), clamped to the floor and ceiling the owner may declare per model in <state>/plans/ho-so-mo-hinh.json. A refused file is a LedgerError.
`collect(ledger)` reads the rows; nothing is written.
"""
import json
import re
from pathlib import Path

from ..ledger import LedgerError

START, FLOOR, CEILING, STREAK = 150, 40, 300, 3
FILE_NAME = 'ho-so-mo-hinh.json'
SPANS = {'ceiling': (40, 2000), 'floor': (10, 2000), 'context': (1, 10_000_000)}
CUTTING = ('truncated', 'too_long')
BAD_FORM = ('bad_patch', 'out_of_scope', 'no_result', 'not_parsed', 'no_block', 'many_blocks', 'empty_block', 'bad_hunk')


def _count(value):
    return isinstance(value, int) and not isinstance(value, bool)


def learn(rows, declared=None):
    declared = declared or {}
    floor, ceiling = declared.get('floor', FLOOR), declared.get('ceiling', CEILING)
    state = {'limit': max(floor, min(START, ceiling)), 'floor': floor, 'ceiling': ceiling, 'calls': 0, 'cuts': 0, 'passes': 0, 'bad_form': 0,
             'max_ok': 0, 'min_cut': None, 'streak': 0}
    for row in rows:
        status, lines = row['status'], row['lines']
        state['calls'] += 1
        if status in CUTTING:
            seen = lines if _count(lines) and lines >= 0 else state['limit']
            state['cuts'] += 1
            state['min_cut'] = seen if state['min_cut'] is None else min(state['min_cut'], seen)
            state['limit'] = max(floor, min(state['limit'], seen) * 3 // 5)
            state['streak'] = 0
        elif status == 'ok':
            state['passes'] += 1
            if _count(lines): state['max_ok'] = max(state['max_ok'], lines)
            state['streak'] += 1
            if state['streak'] == STREAK:
                state['limit'], state['streak'] = min(ceiling, state['limit'] * 5 // 4), 0
        # timeout, quota, error and unknown statuses are not attempts at the answer (contract D2: "hết giờ, hết hạn mức, lỗi máy không đổi ngưỡng"),
        # so they neither count as a pass nor break the run of passes; three passes in a row means three ok rows with no cut or bad-form row between them
        # (checker case L11: ok, ok, timeout, ok -> 187).
        elif status in BAD_FORM:
            state['bad_form'] += 1
            state['streak'] = 0
    return state


def read_declared(state_root):
    """{model: {'ceiling'?, 'floor'?, 'context'?}} from <state>/plans/ho-so-mo-hinh.json; {} without the file; LedgerError naming it when it is not whole."""
    path = Path(state_root) / 'plans' / FILE_NAME

    def bad(why): return LedgerError(f'{FILE_NAME}: {why}')
    try:
        raw = path.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise bad(f'cannot be read ({type(error).__name__})') from None
    try:
        value = json.loads(raw)
    except ValueError:
        raise bad('not JSON') from None
    if not isinstance(value, dict) or set(value) - {'models', 'checked'}: raise bad('an object with models and, if wanted, checked')
    if 'checked' in value and not isinstance(value['checked'], str): raise bad('checked: a date as text')
    models = value.get('models', {})
    if not isinstance(models, dict): raise bad('models: an object of model name to its declaration')
    for name, entry in models.items():
        if not isinstance(entry, dict) or set(entry) - set(SPANS): raise bad(f'{name}: an object with only {", ".join(SPANS)}')
        for key, (low, high) in SPANS.items():
            if key in entry and (not _count(entry[key]) or not low <= entry[key] <= high):
                raise bad(f'{name}.{key}: a whole number from {low} to {high}')
        if entry.get('floor', FLOOR) > entry.get('ceiling', CEILING): raise bad(f'{name}: floor above ceiling')
    return models


def _lines(payload, host, status, snapshots):
    """The line count of one return row: what the run recorded, else the whole text when it can be read, else the text when it was not cut."""
    try:
        if host.get('lines') is not None: return int(host['lines'])
    except (TypeError, ValueError):
        return None
    if status not in ('ok', 'too_long'): return None
    sha = payload.get('sha')
    if isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha):
        try:
            return len(snapshots.read_blob(sha).decode('utf-8', 'replace').splitlines())
        except (OSError, LedgerError):
            return None
    if payload.get('cut_from') is None and isinstance(payload.get('text'), str): return len(payload['text'].splitlines())
    return None


def collect(ledger):
    """{(engine, model): [{'status', 'lines'}]} of every engine_role return row of the ledger, oldest first. Writes nothing."""
    from ..snapshots import Snapshots
    out, store = {}, Snapshots(ledger.state_root)
    with ledger.transaction() as conn:
        if conn is None: return out
        found = conn.execute("SELECT payload FROM events WHERE kind='hook.exchange' AND json_extract(payload,'$.source')='engine_role' "
                             "AND json_extract(payload,'$.direction')='return' ORDER BY seq").fetchall()
    for (text,) in found:
        payload = json.loads(text)
        host = payload.get('host') if isinstance(payload.get('host'), dict) else {}
        engine, model, status = host.get('engine'), payload.get('model'), host.get('status')
        if not (isinstance(engine, str) and isinstance(model, str) and isinstance(status, str)): continue
        out.setdefault((engine, model), []).append({'status': status, 'lines': _lines(payload, host, status, store)})
    return out


def profile_of(ledger, engine, model, history=None, declared=None):
    """learn() of the rows of one (engine, model) with the owner's declaration for the model."""
    history = collect(ledger) if history is None else history
    declared = read_declared(ledger.state_root) if declared is None else declared
    return learn(history.get((engine, model), []), declared.get(model))


def entries(ledger, model=None):
    """[{'engine', 'model', ...learn, 'context', 'price'}] by (engine, model); with `model`, only that one (an empty entry, engine None, without rows)."""
    from . import cost_report
    declared, history = read_declared(ledger.state_root), collect(ledger)
    table = cost_report.read_prices(ledger.state_root)[0]
    keys = sorted(k for k in history if model is None or k[1] == model) or ([(None, model)] if model is not None else [])
    return [dict(learn(history.get(k, []), declared.get(k[1])), engine=k[0], model=k[1], context=declared.get(k[1], {}).get('context'),
                 price=cost_report.price_of(table, k[1])) for k in keys]
