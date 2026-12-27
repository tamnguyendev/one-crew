"""CHIPHI45 (I6, I7): what a session cost, by role and model, from the Claude session logs. Read-only and pure apart from the files it reads.

The main log `<session>.jsonl` is the lead (rows of helper sessions inside it, isSidechain, are skipped); each helper has its own log
`<session>/subagents/agent-<id>.jsonl` and, beside it, `agent-<id>.meta.json` with its `agentType` (a helper without one is `chua-biet`). Every
message.id counts once per file (a later line of the same id wins: the log writes a message again as it grows). Cache writes are split into the one-hour
and the five-minute kind when the log says so (else all five minutes). The price per million tokens comes from `<state>/plans/gia-mo-hinh.json`
({"checked": "YYYY-MM-DD", "models": {name: price}}) or, without it, the built-in table of 26/12/2026. A model outside the table has no price and is not in
the total.
"""
import datetime as dt
import json
from pathlib import Path

KEYS = ('in', 'out', 'cache_read', 'cache_write_5m', 'cache_write_1h')
STALE_DAYS = 60
FILE_NAME = 'gia-mo-hinh.json'
# Source: Anthropic's pricing page, platform.claude.com/docs/en/about-claude/pricing, read 26/12/2026 (USD per million tokens, Claude API,
# standard speed). Haiku 5.5 is the price for prompts up to 100,000 tokens. A model not listed has no price: it is never guessed.
DEFAULT_CHECKED = '2026-12-26'
DEFAULT_TABLE = {
    'claude-fable-5-2': {'in': 8, 'out': 40, 'cache_read': 0.2, 'cache_write_5m': 10, 'cache_write_1h': 16},
    'claude-fable-5-1': {'in': 10, 'out': 50, 'cache_read': 0.25, 'cache_write_5m': 12.5, 'cache_write_1h': 20},
    'claude-opus-5-6': {'in': 4, 'out': 20, 'cache_read': 0.2, 'cache_write_5m': 5, 'cache_write_1h': 8},
    'claude-sonnet-5-6': {'in': 2, 'out': 10, 'cache_read': 0.1, 'cache_write_5m': 2.5, 'cache_write_1h': 4},
    'claude-opus-5-5': {'in': 4, 'out': 20, 'cache_read': 0.2, 'cache_write_5m': 5, 'cache_write_1h': 8},
    'claude-sonnet-5-5': {'in': 2, 'out': 10, 'cache_read': 0.1, 'cache_write_5m': 2.5, 'cache_write_1h': 4},
    'claude-haiku-5-5': {'in': 0.1, 'out': 0.5, 'cache_read': 0.01, 'cache_write_5m': 0.125, 'cache_write_1h': 0.2},
}


def price_of(table, model):
    """The price of a model: the exact name, else the longest key the name continues after a dash (a dated or suffixed name); else None."""
    if not isinstance(model, str) or not model or not isinstance(table, dict): return None
    if model in table: return table[model]
    hits = [key for key in table if isinstance(key, str) and model.startswith(key + '-')]
    return table[max(hits, key=len)] if hits else None


def usd(usage, price):
    """Dollars of a usage {in, out, cache_read, cache_write_5m, cache_write_1h} at a price per million tokens of the same keys."""
    return sum(usage[k] * price[k] for k in KEYS) / 1e6


def _number(value):
    return type(value) in (int, float)


def read_prices(state_root):
    """(table, source, checked): the owner's file ('tep') when it is whole, else the built-in table ('mac-dinh')."""
    try:
        value = json.loads((Path(state_root) / 'plans' / FILE_NAME).read_text(encoding='utf-8-sig'))
        models = value['models']
        table = {name: {k: p[k] for k in KEYS} for name, p in models.items() if isinstance(p, dict) and all(_number(p.get(k)) for k in KEYS)}
        checked = value.get('checked')
        if not isinstance(models, dict) or not isinstance(checked, str): raise ValueError('shape')
        return table, 'tep', checked
    except Exception:                                   # noqa: BLE001 - a missing or broken file is the built-in table
        return dict(DEFAULT_TABLE), 'mac-dinh', DEFAULT_CHECKED


def stale(checked, today=None):
    """True when the price table was checked more than STALE_DAYS ago (or the date cannot be read)."""
    try:
        day = dt.date.fromisoformat(str(checked)[:10])
    except ValueError:
        return True
    return ((today or dt.date.today()) - day).days > STALE_DAYS


def _usage(raw):
    def whole(key): return raw[key] if type(raw.get(key)) is int else 0
    total = whole('cache_creation_input_tokens')
    split = raw.get('cache_creation') if isinstance(raw.get('cache_creation'), dict) else None
    if split and all(type(split.get(k)) is int for k in ('ephemeral_1h_input_tokens', 'ephemeral_5m_input_tokens')):
        w1, w5 = split['ephemeral_1h_input_tokens'], split['ephemeral_5m_input_tokens']
    else:
        w1, w5 = 0, total
    return {'in': whole('input_tokens'), 'out': whole('output_tokens'), 'cache_read': whole('cache_read_input_tokens'), 'cache_write_5m': w5, 'cache_write_1h': w1}


def _messages(path, lead, seen):
    """[(model, usage)] of one log, one per message.id (the last line of an id wins, the id keeps its first place). `seen` holds the ids of the logs read
    before (the lead first, then the helpers by file name): an id counts once in the whole session, in the first log that has it."""
    got = {}
    try:
        with Path(path).open('rb') as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if not isinstance(row, dict) or row.get('type') != 'assistant' or not isinstance(row.get('message'), dict): continue
                if lead and row.get('isSidechain'): continue
                message = row['message']
                if not isinstance(message.get('usage'), dict) or not isinstance(message.get('id'), str): continue
                if message['id'] in seen: continue
                got[message['id']] = (message.get('model') or '?', _usage(message['usage']))
    except OSError:
        return []
    seen.update(got)
    return list(got.values())


def aggregate(path):
    """[{'role', 'model', in, out, cache_read, cache_write_5m, cache_write_1h, 'msgs'}] sorted by (role, model) for the main log and its helpers."""
    path = Path(path)
    acc = {}

    def add(role, rows):
        for model, usage in rows:
            a = acc.setdefault((role, model), {**dict.fromkeys(KEYS, 0), 'msgs': 0})
            for k in KEYS: a[k] += usage[k]
            a['msgs'] += 1

    seen = set()
    add('lead', _messages(path, True, seen))
    sub = path.parent / path.stem / 'subagents'
    for f in sorted(sub.glob('agent-*.jsonl')) if sub.is_dir() else []:
        role = 'chua-biet'
        try:
            role = json.loads(f.with_suffix('.meta.json').read_text(encoding='utf-8-sig')).get('agentType') or 'chua-biet'
        except Exception:                               # noqa: BLE001 - no meta, or a broken one: unknown role
            pass
        add(role if isinstance(role, str) else 'chua-biet', _messages(f, False, seen))
    return [dict(role=r, model=m, **v) for (r, m), v in sorted(acc.items())]


def model_drift(rows, contract):
    """One warning per role of the contract (assignment.roles) that ran a model other than the one it declared."""
    roles = ((contract or {}).get('assignment') or {}).get('roles')
    warnings = []
    for role in roles if isinstance(roles, list) else []:
        if not isinstance(role, dict) or not role.get('name') or not isinstance(role.get('model'), str): continue
        declared = role['model']
        ran = sorted({r['model'] for r in rows if r['role'] == role['name'] and r['model'] != declared and not str(r['model']).startswith(declared + '-')})
        if ran: warnings.append(f'vai {role["name"]} khai {declared} nhung da chay {", ".join(ran)}')
    return warnings


def render(value):
    """The report as text."""
    lines = [f'Bang gia: {value["prices"]}']
    for r in value['rows']:
        tail = f'{r["usd"]:.4f} USD' if r['usd'] is not None else 'chua co gia'
        lines.append(f'  {r["role"]} · {r["model"]} · {r["msgs"]} tin · vao {r["in"]} ra {r["out"]} doc-cache {r["cache_read"]} '
                     f'ghi-cache 5p {r["cache_write_5m"]} 1h {r["cache_write_1h"]} · {tail}')
    lines.append(f'Tong (chi cac dong co gia): {value["total_usd"]:.4f} USD')
    tools = value.get('lead_tools') or {}
    if tools: lines.append('Lead tu dung: ' + ', '.join(f'{k} {v["calls"]} lan {v["chars"]} ky tu' for k, v in tools.items()))
    lines += ['Canh bao: ' + w for w in value['warnings']]
    return '\n'.join(lines) + '\n'
