"""CHIPHI45 (I1-I3): the lead's context watch. `hook check` reminds the LEAD session (a call without agent_id) of a plan that edits code with declared roles
to compact and hand the reading to a role (150 thousand tokens), and to build a handoff and ask for a new lead (300 thousand). It only reminds: it never
blocks, never asks, and any error is silence.

Pure helpers (the files they read are the owner's `plans/chi-phi.json` and the session transcript):
  level / due        which threshold a size crossed, and whether that threshold may speak again (at most 3 times each, again only after 50 thousand more)
  thresholds / off   the owner's limits (`{"low": n, "high": n, "off": true}`); a wrong value means the built-in pair, both of them
  context_tokens     the size of the main chain's last assistant turn (the same reading as tach_phien)
  tally              an incremental count of the lead's tool calls and of the characters of their results, from a saved offset
  note               the text of one reminder
"""
import json
from pathlib import Path

from . import tach_phien

MARK = '[ngu-canh]'
CONFIG_NAME = 'chi-phi.json'
DEFAULT_LOW, DEFAULT_HIGH = 150_000, 300_000
STEP, MAX_TIMES = 50_000, 3


def level(tokens, low=DEFAULT_LOW, high=DEFAULT_HIGH):
    """None, 'low' or 'high' for a context size; anything that is not a whole number of zero or more is None."""
    if type(tokens) is not int or tokens < 0: return None
    if tokens >= high: return 'high'
    if tokens >= low: return 'low'
    return None


def _config(state_root):
    if not state_root: return {}
    try:
        value = json.loads((Path(state_root) / 'plans' / CONFIG_NAME).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def thresholds(state_root):
    """(low, high) of the owner's file; a missing key is the built-in one, a wrong value or order is the built-in pair."""
    given = _config(state_root)
    low, high = given.get('low', DEFAULT_LOW), given.get('high', DEFAULT_HIGH)
    for value in (low, high):
        if type(value) is not int or value <= 0: return DEFAULT_LOW, DEFAULT_HIGH
    if low >= high: return DEFAULT_LOW, DEFAULT_HIGH
    return low, high


def off(state_root):
    """True only when the owner's file says `"off": true`."""
    return _config(state_root).get('off') is True


def due(mine, level, tokens):
    """May this threshold speak? `mine` is {'low': [times, tokens at the last time], 'high': [...]}."""
    times, last = (mine.get(level) or [0, 0]) if isinstance(mine, dict) else (0, 0)
    if times >= MAX_TIMES: return False
    return times == 0 or tokens >= last + STEP


def context_tokens(path):
    """The size of the main chain's last assistant turn, or None (no file, no turn, or the session was compacted after it)."""
    try:
        turn = tach_phien.last_turn(str(path))
    except Exception:                                   # noqa: BLE001 - a reminder never locks the session
        return None
    return turn[0] if turn else None


def _empty():
    return {'offset': 0, 'ids': {}, 'calls': {}, 'chars': {}}


def _chars(content):
    if isinstance(content, str): return len(content)
    if isinstance(content, list): return sum(len(x.get('text') or '') for x in content if isinstance(x, dict) and isinstance(x.get('text'), str))
    return 0


def tally(path, state=None):
    """The state (offset, ids, calls, chars) after reading the whole lines the file gained since state['offset']. A half line (no newline yet) waits for
    the next call; helper sessions (isSidechain) are skipped; a file shorter than the offset is counted again from its start; a missing file changes
    nothing; a log that exists but cannot be read gives None."""
    st = _empty()
    if isinstance(state, dict):
        st = {'offset': state.get('offset', 0) if type(state.get('offset')) is int else 0, 'ids': dict(state.get('ids') or {}),
              'calls': dict(state.get('calls') or {}), 'chars': dict(state.get('chars') or {})}
        if isinstance(state.get('done'), dict): st['done'] = dict(state['done'])
    try:
        with Path(path).open('rb') as stream:
            size = stream.seek(0, 2)
            if size < st['offset']: st = _empty()
            stream.seek(st['offset'])
            chunk = stream.read(size - st['offset'])
    except FileNotFoundError:
        return st
    except OSError:                                     # the log exists but cannot be read: None, so a caller stays silent instead of trusting old counters
        return None
    cut = chunk.rfind(b'\n')
    used = cut + 1 if cut >= 0 else 0
    for line in chunk[:used].split(b'\n'):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(row, dict) or row.get('isSidechain'): continue
        message = row.get('message')
        blocks = message.get('content') if isinstance(message, dict) else None
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict): continue
            if block.get('type') == 'tool_use' and isinstance(block.get('id'), str):
                if block['id'] not in st['ids']:
                    st['ids'][block['id']] = block.get('name')
                    st['calls'][block.get('name')] = st['calls'].get(block.get('name'), 0) + 1
            elif block.get('type') == 'tool_result':
                rid = block.get('tool_use_id')
                if isinstance(rid, str):                           # a result repeated in later rows adds nothing: one count per tool_use_id
                    done = st.setdefault('done', {})
                    if rid in done: continue
                    done[rid] = 1
                name = st['ids'].get(rid, '(khong ro)')
                st['chars'][name] = st['chars'].get(name, 0) + _chars(block.get('content'))
    st['offset'] += used
    return st




def note(level, tokens, state):
    """The text of one reminder: the size, how many files the lead read itself, what to do."""
    calls = (state.get('calls') or {}).get('Read', 0)
    chars = (state.get('chars') or {}).get('Read', 0)
    head = f'{MARK} Phiên lead đang giữ khoảng {tokens // 1000} nghìn token; lead tự đọc bằng Read {calls} lần, {chars} ký tự kết quả.'
    if level == 'high':
        return (head + ' Đã quá ngưỡng cao: dựng bàn giao từ sổ bằng `onecrew track handoff make <kế hoạch> --next "<bước kế>"` rồi nhờ người điều phối mở lead mới '
                'đọc `track handoff show`.')
    return head + ' Hãy nén ngữ cảnh và giao việc đọc, lọc, tóm tắt cho vai đã khai thay vì tự đọc.'
